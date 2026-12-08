import {
    method, prop, SmartContract, assert, hash256, sha256, len, slice,
    toByteString, Utils, ByteString, FixedArray, Sha256,
} from 'scrypt-ts'

/**
 * QPS2 — BoxSV #42, design/issue42/G2.md sections 1-4 (slice 2b): the ONE-OUTPUT launch template.
 *
 * A Box is one output. Identity is immutable codePart (network, issuerId, collectionId, boxId);
 * everything that rotates is the @prop(true) state suffix, so the successor is always
 * `this.getStateScript()` — on chain the same bytes as off-chain `getNewStateScript()` on the spent
 * script — and the hashOutputs check fixes the complete output blob.
 *
 * Authorization is one Lamport-256 one-time signature (G1 byte contract, MSB-first) over
 *   M = SHA256("BoxSV/QPS2" || 00 || network || boxId32 || genLE8 || action || role(00) || target32
 *              || SHA256(SHA256(preimage)))
 * where preimage is the ALL|FORKID (0x41) sighash preimage the compiler's OP_PUSH_TX gadget
 * validates against the executing input. The public key is supplied as a witness and must hash to
 * the committed owner (key ID = SHA256(512 public elements)).
 *
 * Template constants of G2.md section 2 that are not constructor arguments: version 0x02 is the
 * tx nVersion assert; templateKind 0x00 (one-output launch) and role 0x00 are compiled in.
 *
 * Slice 2b implements seal / transfer / open only. reseal, value rules, list/delist/claim, import
 * and downgrade arrive in slice 2c; price/sellerHash are deliberately absent from the state.
 *
 * LOCAL VM VECTORS ONLY. Not deployed, not broadcast, no relay/miner-policy or node result.
 */
export class Qps2Box extends SmartContract {
    // ---- codePart: immutable identity (G2.md section 2) ----
    @prop() readonly network: bigint // 00 fixture, 01 testnet, 02 mainnet
    @prop() readonly issuerId: Sha256
    @prop() readonly collectionId: Sha256
    @prop() readonly boxId: Sha256 // genesis identifier, never a label

    // ---- state suffix (rewritten by every Box transaction) ----
    @prop(true) owner: Sha256 // Lamport key ID = SHA256(all 512 public elements)
    @prop(true) phase: bigint // 0 PACKED, 1 SEALED, 2 OPENED
    @prop(true) sealNo: bigint
    @prop(true) gen: bigint // +1 on every Box transaction; the message binds it
    @prop(true) contentRef: Sha256 // manifest hash of what is inside this seal

    constructor(
        network: bigint,
        issuerId: Sha256,
        collectionId: Sha256,
        boxId: Sha256,
        owner: Sha256,
        phase: bigint,
        sealNo: bigint,
        gen: bigint,
        contentRef: Sha256,
    ) {
        super(...arguments)
        this.network = network
        this.issuerId = issuerId
        this.collectionId = collectionId
        this.boxId = boxId
        this.owner = owner
        this.phase = phase
        this.sealNo = sealNo
        this.gen = gen
        this.contentRef = contentRef
    }

    /**
     * The single public entry point. `action` is the G2.md section 4 byte: 0x01 seal,
     * 0x02 transfer, 0x03 open. One dispatcher is used on purpose: sCrypt inlines every method
     * call, so one public method per action would carry the ~30 KB Lamport verifier once per
     * action (three times here, eleven times for the full section 4 table).
     */
    @method()
    public move(
        action: bigint,
        pqSig: FixedArray<ByteString, 256>, // revealed secrets, one per digest bit, MSB first
        pqPk: FixedArray<ByteString, 512>, // public elements, serialized (i,0),(i,1) for i=0..255
        target: Sha256, // next owner's key ID
        manifest: Sha256, // content manifest hash (used by seal only)
        changeAmount: bigint, // fee change, 0 = no change output
        changeHash160: ByteString, // P2PKH hash160 of the fee-change output
    ) {
        // ---- preimage checks: the gadget has already bound the preimage to the executing input ----
        assert(this.ctx.sigHashType == toByteString('41'), 'sighash must be ALL|FORKID 0x41')
        assert(this.ctx.version == toByteString('02000000'), 'tx version must be 02000000')

        // ---- the spent state (read from the spent script's suffix) must be well-formed ----
        const ZERO32 = toByteString('0000000000000000000000000000000000000000000000000000000000000000')
        assert(len(this.owner) == 32n && len(this.contentRef) == 32n, 'state lengths')
        assert(this.phase <= 2n, 'unknown phase')

        // ---- witness shape ----
        assert(action >= 1n && action <= 3n, 'unknown action')
        assert(len(target) == 32n, 'target 32 bytes')
        assert(target != ZERO32, 'target must be non-zero')
        assert(target != this.owner, 'target must differ from the current owner')
        assert(len(manifest) == 32n, 'manifest 32 bytes')
        assert(changeAmount >= 0n, 'negative change')
        assert(len(changeHash160) == 20n, 'change hash160 20 bytes')

        // ---- G1 message over the bound preimage ----
        const tag = toByteString('426f7853562f51505332') // ASCII BoxSV/QPS2
        const M = sha256(
            tag +
            toByteString('00') +
            Utils.toLEUnsigned(this.network, 1n) +
            this.boxId +
            Utils.toLEUnsigned(this.gen, 8n) +
            Utils.toLEUnsigned(action, 1n) +
            toByteString('00') + // role: always 0 in the one-output template
            target +
            sha256(sha256(this.ctx.serialize())),
        )

        // ---- Lamport key ID: SHA256 over all 512 public elements ----
        let pkConcat = toByteString('')
        for (let i = 0; i < 512; i++) {
            assert(len(pqPk[i]) == 32n, 'pqPk element 32 bytes')
            pkConcat = pkConcat + pqPk[i]
        }
        assert(sha256(pkConcat) == this.owner, 'Lamport key ID != committed owner')

        // ---- Lamport verify, MSB first (G1) ----
        // Digest bit i (= b*8 + j) is bit (7 - j) of digest byte b: the digest read as a big-endian 256-bit
        // integer, the usual reading of a hash. G1 does not say how the 32 bytes become a number; the other
        // reading (little-endian integer, bytes from 31 down) is verified by `compile.js --alt bit-order-le`.
        // The byte is taken as an unsigned number 0..255, without 256-bit arithmetic: scryptc lowers every
        // rshift() — literal amount or not — to its generic ~75-op algorithm, so shifting a 32-byte digest as
        // one integer costs 20 KB here; the byte form is 11 KB.
        for (let b = 0; b < 32; b++) {
            const v = Utils.fromLEUnsigned(slice(M, BigInt(b), BigInt(b) + 1n))
            const b7 = v / 128n % 2n
            const b6 = v / 64n % 2n
            const b5 = v / 32n % 2n
            const b4 = v / 16n % 2n
            const b3 = v / 8n % 2n
            const b2 = v / 4n % 2n
            const b1 = v / 2n % 2n
            const b0 = v % 2n
            const s7 = pqSig[b * 8]
            assert(len(s7) == 32n, 'pqSig element 32 bytes')
            assert(sha256(s7) == (b7 == 0n ? pqPk[16 * b] : pqPk[16 * b + 1]), 'Lamport preimage mismatch')
            const s6 = pqSig[b * 8 + 1]
            assert(len(s6) == 32n, 'pqSig element 32 bytes')
            assert(sha256(s6) == (b6 == 0n ? pqPk[16 * b + 2] : pqPk[16 * b + 3]), 'Lamport preimage mismatch')
            const s5 = pqSig[b * 8 + 2]
            assert(len(s5) == 32n, 'pqSig element 32 bytes')
            assert(sha256(s5) == (b5 == 0n ? pqPk[16 * b + 4] : pqPk[16 * b + 5]), 'Lamport preimage mismatch')
            const s4 = pqSig[b * 8 + 3]
            assert(len(s4) == 32n, 'pqSig element 32 bytes')
            assert(sha256(s4) == (b4 == 0n ? pqPk[16 * b + 6] : pqPk[16 * b + 7]), 'Lamport preimage mismatch')
            const s3 = pqSig[b * 8 + 4]
            assert(len(s3) == 32n, 'pqSig element 32 bytes')
            assert(sha256(s3) == (b3 == 0n ? pqPk[16 * b + 8] : pqPk[16 * b + 9]), 'Lamport preimage mismatch')
            const s2 = pqSig[b * 8 + 5]
            assert(len(s2) == 32n, 'pqSig element 32 bytes')
            assert(sha256(s2) == (b2 == 0n ? pqPk[16 * b + 10] : pqPk[16 * b + 11]), 'Lamport preimage mismatch')
            const s1 = pqSig[b * 8 + 6]
            assert(len(s1) == 32n, 'pqSig element 32 bytes')
            assert(sha256(s1) == (b1 == 0n ? pqPk[16 * b + 12] : pqPk[16 * b + 13]), 'Lamport preimage mismatch')
            const s0 = pqSig[b * 8 + 7]
            assert(len(s0) == 32n, 'pqSig element 32 bytes')
            assert(sha256(s0) == (b0 == 0n ? pqPk[16 * b + 14] : pqPk[16 * b + 15]), 'Lamport preimage mismatch')
        }
        // @bit-loop-end

        // ---- state machine (G2.md section 4) ----
        if (action == 1n) {
            assert(this.phase == 0n, 'seal requires PACKED')
            assert(this.sealNo == 0n, 'PACKED requires sealNo 0')
            assert(this.contentRef == ZERO32, 'PACKED requires contentRef 0')
            assert(manifest != ZERO32, 'manifest must be non-zero')
            this.sealNo = 1n
            this.contentRef = manifest
            this.phase = 1n
        } else if (action == 2n) {
            assert(this.phase == 1n || this.phase == 2n, 'transfer requires SEALED or OPENED')
        } else {
            assert(this.phase == 1n, 'open requires SEALED')
            this.phase = 2n
        }
        assert(this.gen < 0xffffffffffffffffn, 'generation overflow')
        this.owner = target
        this.gen = this.gen + 1n

        // ---- outputs: exactly the Box output plus the declared fee change ----
        const value = this.ctx.utxo.value
        assert(value >= 1n, 'Box value must be positive')
        const outputs = Utils.buildOutput(this.getStateScript(), value)
        let change = toByteString('')
        if (changeAmount > 0n) {
            change = Utils.buildOutput(
                toByteString('76a914') + changeHash160 + toByteString('88ac'),
                changeAmount,
            )
        }
        assert(this.ctx.hashOutputs == hash256(outputs + change), 'outputs must be exactly the Box output plus the declared change')
    }
}
