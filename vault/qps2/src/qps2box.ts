import {
    method, prop, SmartContract, assert, hash256, sha256, len, slice,
    toByteString, Utils, ByteString, FixedArray, Sha256,
} from 'scrypt-ts'

/**
 * QPS2 — BoxSV #42, design/issue42/G2.md sections 1-5 (slices 2b + 2c): the ONE-OUTPUT launch template.
 *
 * A Box is one output. Identity is immutable codePart (network, issuerId, collectionId, boxId);
 * everything that rotates is the @prop(true) state suffix, so the successor is always
 * `this.getStateScript()` — on chain the same bytes as off-chain `getNewStateScript()` on the spent
 * script — and the hashOutputs check fixes the complete output blob.
 *
 * Authorization of every owner action is one Lamport-256 one-time signature (G1 byte contract, MSB-first) over
 *   M = SHA256("BoxSV/QPS2" || 00 || network || boxId32 || genLE8 || action || role(00) || target32
 *              || SHA256(SHA256(preimage)))
 * where preimage is the ALL|FORKID (0x41) sighash preimage the compiler's OP_PUSH_TX gadget
 * validates against the executing input. The public key is supplied as a witness and must hash to
 * the committed owner (key ID = SHA256(512 public elements)).
 *
 * `claim` (action 09) is the one path that takes no owner signature: it is a separate public method with
 * its own witness, so it never reads a Lamport signature and `move` never reads the claim witness. The two
 * paths are disjoint in both directions:
 *   - `move` accepts action bytes 01..08 only (09, 0A, 0B are rejected in its header before any key is read);
 *   - `claim` accepts the selector 09 only and performs exactly one transition, gated by `price > 0` and by
 *     the exact payout of `price` sats to `sellerHash` (rebuilt and checked against hashOutputs).
 * sCrypt's own public-method selector (the last unlock item, OP_0 = move, OP_1 = claim) only chooses which
 * body runs; each body verifies everything it needs from its own arguments, the spent suffix and the preimage.
 *
 * Template constants of G2.md section 2 that are not constructor arguments: version 0x02 is the
 * tx nVersion assert; templateKind 0x00 (one-output launch) and role 0x00 are compiled in.
 *
 * Not built: `downgrade` (0B — pending owner confirmation, G2 D6) and the Classic-side `upgrade` transition
 * that feeds `import` (slice 5). On the QPS2 side `import` is a genesis builder (lib.js), not a method.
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
    @prop(true) price: bigint // sats, 0 = not for sale
    @prop(true) sellerHash: ByteString // hash160 (20 B) of the seller's payout address while price > 0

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
        price: bigint,
        sellerHash: ByteString,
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
        this.price = price
        this.sellerHash = sellerHash
    }

    /**
     * Every owner action of G2.md section 4 except claim: `action` is the byte 01 seal, 02 transfer,
     * 03 open, 04 withdraw, 05 reseal, 06 addValue, 07 list, 08 delist. One dispatcher is used on purpose:
     * sCrypt inlines every method call, so one public method per action would carry the ~30 KB Lamport
     * verifier once per action.
     *
     * Value rules (G2.md section 5): `newValue` is the value of the successor Box output. It equals the spent
     * value on every action except withdraw (V - R, plus an exact P2PKH exit of R) and addValue (V + delta).
     * The rebuilt blob (Box output + declared exit + declared change) is checked against hashOutputs, so
     * no other output can exist. The fee is not in the preimage: the payer's contribution beyond the fee is
     * not observable on chain, `delta` is the witness amount constrained by V' == V + delta.
     *
     * Listing rule (G2.md section 4, owner decision D22 — "No. Once it's sold, they cannot take it back."):
     * a listing lives on one state only, the one its owner listed. Only `list` (07) writes price/sellerHash;
     * every other owner action — transfer, open, reseal, withdraw, addValue, seal and delist — zeroes both in
     * the successor (price := 0, sellerHash := 20 zero bytes), so a moved Box can never be claimed at the old
     * price. The contract zeroes them itself: no witness can keep a listing alive across a move. `claim` (09)
     * zeroes both in its own fixed transition, so from then on claim can only spend a Box whose last move was list.
     */
    @method()
    public move(
        action: bigint,
        pqSig: FixedArray<ByteString, 256>, // revealed secrets, one per digest bit, MSB first
        pqPk: FixedArray<ByteString, 512>, // public elements, serialized (i,0),(i,1) for i=0..255
        target: Sha256, // next owner's key ID
        manifest: Sha256, // content manifest hash (used by seal and reseal only)
        newValue: bigint, // value of the successor Box output
        amount: bigint, // withdraw: R; addValue: delta; list: price. Ignored by the other actions.
        payHash160: ByteString, // withdraw: exit hash160; list: sellerHash. Ignored by the other actions.
        changeAmount: bigint, // fee change, 0 = no change output
        changeHash160: ByteString, // P2PKH hash160 of the fee-change output
    ) {
        // ---- preimage checks: the gadget has already bound the preimage to the executing input ----
        assert(this.ctx.sigHashType == toByteString('41'), 'sighash must be ALL|FORKID 0x41')
        assert(this.ctx.version == toByteString('02000000'), 'tx version must be 02000000')

        // ---- the spent state (read from the spent script's suffix) must be well-formed ----
        const ZERO32 = toByteString('0000000000000000000000000000000000000000000000000000000000000000')
        assert(len(this.owner) == 32n && len(this.contentRef) == 32n && len(this.sellerHash) == 20n, 'state lengths')
        assert(this.phase <= 2n, 'unknown phase')

        // ---- witness shape. The range is the selector rule: 09 (claim), 0A (import) and 0B (downgrade) are
        // not owner actions and are rejected here, before any key material is read. ----
        assert(action >= 1n && action <= 8n, 'unknown action')
        assert(len(target) == 32n, 'target 32 bytes')
        assert(target != ZERO32, 'target must be non-zero')
        assert(target != this.owner, 'target must differ from the current owner')
        assert(len(manifest) == 32n, 'manifest 32 bytes')
        assert(len(payHash160) == 20n, 'pay hash160 20 bytes')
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

        // ---- value rules (G2.md section 5) ----
        const value = this.ctx.utxo.value
        assert(value >= 1n && newValue >= 1n, 'Box value must be positive')
        let boxValue = value
        let payout = toByteString('')
        if (action == 4n) {
            // withdraw: V' == V - R with 1 <= R <= V - 1 (the bounds follow from R >= 1 and V' >= 1), plus an
            // exact P2PKH exit output of R sats to the witnessed hash160
            assert(this.phase == 2n, 'withdraw requires OPENED')
            assert(amount >= 1n, 'withdraw: R must be at least 1')
            assert(newValue == value - amount, "withdraw: V' must equal V - R")
            boxValue = newValue
            payout = Utils.buildOutput(toByteString('76a914') + payHash160 + toByteString('88ac'), amount)
        } else if (action == 6n) {
            // addValue: V' == V + delta, delta >= 1, any phase
            assert(amount >= 1n, 'addValue: delta must be at least 1')
            assert(newValue == value + amount, "addValue: V' must equal V + delta")
            boxValue = newValue
        } else {
            // every other action carries the value unchanged: nothing leaves the Box while SEALED.
            // (Withdraw and addValue above change owner/gen and value; the non-list rule below also
            // clears any listing they carry.)
            assert(newValue == value, 'value must be preserved')
        }

        // ---- state machine (G2.md section 4) ----
        // The chain is exhaustive for 01..08: 01, 02, 03, 05, 07, 08 below, 04 and 06 above (they change only
        // owner/gen). An action byte outside 01..08 never reaches this point (header rule, proven by the
        // `move-selector` differential).
        if (action == 7n || action == 8n) {
            assert(this.phase == 1n || this.phase == 2n, 'list and delist require SEALED or OPENED')
        }
        if (action == 1n) {
            assert(this.phase == 0n, 'seal requires PACKED')
            assert(this.sealNo == 0n, 'PACKED requires sealNo 0')
            assert(this.contentRef == ZERO32, 'PACKED requires contentRef 0')
            assert(manifest != ZERO32, 'manifest must be non-zero')
            this.sealNo = 1n
            this.contentRef = manifest // seal
            this.phase = 1n
        } else if (action == 3n) {
            assert(this.phase == 1n, 'open requires SEALED')
            this.phase = 2n
        } else if (action == 5n) {
            // reseal: the new manifest hash replaces the old one. "New manifest = old minus exactly the
            // withdrawn items" is a property of the manifests themselves and is checked by the checker
            // against the chain history; on chain only the hash changes.
            assert(this.phase == 2n, 'reseal requires OPENED')
            assert(manifest != ZERO32, 'reseal manifest must be non-zero')
            this.sealNo = this.sealNo + 1n
            this.contentRef = manifest // reseal
            this.phase = 1n
        } else if (action == 7n) {
            assert(amount > 0n, 'list requires a price above zero')
            this.price = amount
            this.sellerHash = payHash160
        } else if (action == 8n) {
            // delist: the listing is cleared by the non-list rule below (price := 0, sellerHash := zero20)
        } else if (action == 2n) {
            assert(this.phase == 1n || this.phase == 2n, 'transfer requires SEALED or OPENED')
        }
        // Listing ends on every non-list move (VAULT-0005 action table): transfer, open, reseal, withdraw,
        // addValue, seal and delist of a listed Box write price := 0 and sellerHash := zero20 in the successor.
        // Only list (07) sets a price; claim zeroes both in its own fixed transition above. A Box therefore
        // carries a listing only while it sits still: the first owner move after list ends the sale, so a
        // transferred / opened / resealed Box can never be claimed at the old price.
        if (action != 7n) {
            this.price = 0n
            this.sellerHash = toByteString('0000000000000000000000000000000000000000')
        }
        assert(this.gen < 0xffffffffffffffffn, 'generation overflow')
        this.owner = target
        this.gen = this.gen + 1n

        // ---- outputs: exactly the Box output, the declared exit (withdraw) and the declared fee change ----
        const outputs = Utils.buildOutput(this.getStateScript(), boxValue) + payout
        let change = toByteString('')
        if (changeAmount > 0n) {
            change = Utils.buildOutput(
                toByteString('76a914') + changeHash160 + toByteString('88ac'),
                changeAmount,
            )
        }
        assert(this.ctx.hashOutputs == hash256(outputs + change), 'outputs must be exactly the Box output plus the declared payout and change')
    }

    /**
     * claim (09) — G2.md section 4: NO owner signature. Anyone who pays `price` sats to `sellerHash` inside
     * this transaction becomes the owner. Lamport-free by construction: this method has no signature
     * argument, so no Lamport material is read or accepted here, and it performs one fixed transition:
     * owner := target, gen + 1, price := 0, sellerHash := 0, Box value unchanged.
     */
    @method()
    public claim(
        action: bigint, // selector: must be 09
        target: Sha256, // the claimant's fresh key ID
        changeAmount: bigint, // fee change of the claimant, 0 = no change output
        changeHash160: ByteString,
    ) {
        assert(action == 9n, 'claim selector must be 09')
        assert(this.ctx.sigHashType == toByteString('41'), 'claim: sighash must be ALL|FORKID 0x41')
        assert(this.ctx.version == toByteString('02000000'), 'claim: tx version must be 02000000')

        // ---- the sale must be open ----
        assert(this.price > 0n, 'claim requires price > 0')
        assert(this.phase == 1n || this.phase == 2n, 'claim requires SEALED or OPENED')

        // ---- witness shape: the claimant must rotate to a fresh, non-zero key ----
        const ZERO32 = toByteString('0000000000000000000000000000000000000000000000000000000000000000')
        assert(len(target) == 32n, 'claim: target 32 bytes')
        assert(target != ZERO32, 'claim: target must be non-zero')
        assert(target != this.owner, 'claim: target must differ from the seller key')
        assert(changeAmount >= 0n, 'claim: negative change')
        assert(len(changeHash160) == 20n, 'claim: change hash160 20 bytes')

        // ---- the fixed transition ----
        const salePrice = this.price
        const seller = this.sellerHash
        assert(this.gen < 0xffffffffffffffffn, 'claim: generation overflow')
        this.owner = target
        this.gen = this.gen + 1n
        this.price = 0n // claim
        this.sellerHash = toByteString('0000000000000000000000000000000000000000')

        // ---- outputs: the Box output (value unchanged), the payout of exactly `price` to sellerHash, change ----
        const value = this.ctx.utxo.value
        assert(value >= 1n, 'claim: Box value must be positive')
        const outputs = Utils.buildOutput(this.getStateScript(), value) +
            Utils.buildOutput(toByteString('76a914') + seller + toByteString('88ac'), salePrice)
        let change = toByteString('')
        if (changeAmount > 0n) {
            change = Utils.buildOutput(
                toByteString('76a914') + changeHash160 + toByteString('88ac'),
                changeAmount,
            )
        }
        assert(this.ctx.hashOutputs == hash256(outputs + change), 'claim outputs must be exactly the Box output, the payout and the change')
    }
}
