import {
    method,
    prop,
    SmartContract,
    assert,
    hash256,
    sha256,
    slice,
    len,
    toByteString,
    Utils,
    ByteString,
    PubKey,
    Sig,
    Sha256,
} from 'scrypt-ts'

/**
 * VAULT-0004 - BoxSV Classic tier: the VAULT-0001 lifecycle plus the `upgrade` transition.
 * design/issue42/G2.md D5 and section 10 slice 5. A NEW contract: the deployed VAULT-0001
 * (vault.ts, artifacts/vault.json) is not touched and its boxes can never be upgraded in place.
 *
 * Lifecycle = VAULT-0001 as this repo implements it, with the ordinary owner key (ECDSA):
 * sealed at mint, `transfer` in either state, `open` SEALED -> OPENED, no reseal.
 *
 * `upgrade` (owner-signed, either state a transfer is allowed in) spends the Classic box into
 * ONE output locked by the QPS2 covenant in continuation form:
 *   - identity carried: issuerId, collectionId, boxId, contentRef, sealNo;
 *   - phase mapped: Classic SEALED -> QPS2 SEALED (1), Classic OPENED -> QPS2 OPENED (2);
 *   - gen 0, price 0, sellerHash 0, owner = `qpsOwner`, a QPS2 Lamport key ID from the witness;
 *   - the Box value is carried whole; nothing else is created but the declared fee change.
 *
 * Template pinning. `qpsTemplateHash` is set at Classic mint and no transition rewrites it.
 * The QPS2 output script is a witness (`qpsScript`), so it is pinned byte for byte:
 *   - SHA-256(code region with the boxId slot zeroed) == qpsTemplateHash  (G2.md section 7);
 *   - the issuerId / collectionId / boxId literals of the code region equal this box's own;
 *   - the canonical-zero genesis literals are present (the official-Box rule);
 *   - the state tail is REBUILT from the Classic state and the witnessed key ID and must be
 *     equal, so nothing in the successor is free to differ.
 * The layout constants are those of the compiled QPS2 artifact, established from its bytes by
 * vault/qps2/template.js (evidence/qps2-template.json); classic/vectors.js checks them against
 * that evidence and against a real output built by vault/qps2/lib.js. A recompiled QPS2
 * template (other code length or offsets) needs this contract recompiled with it.
 *
 * LOCAL VM VECTORS ONLY. Not deployed, not broadcast.
 */
export class VaultClassic extends SmartContract {
    // ---- codePart: immutable identity ----
    @prop() readonly issuerId: Sha256
    @prop() readonly collectionId: Sha256
    @prop() readonly boxId: Sha256 // the QPS2 output must carry the same boxId
    @prop() readonly contentRef: Sha256 // immutable content commitment (VAULT-0001)

    // ---- state suffix (rewritten by every Classic transaction) ----
    @prop(true) boxState: bigint // 0n = SEALED, 1n = OPENED (VAULT-0001)
    @prop(true) sealNo: bigint // seal number at mint; no Classic transition rewrites it
    @prop(true) qpsTemplateHash: Sha256 // masked template hash of the QPS2 template this Box may upgrade to
    @prop(true) owner: PubKey

    constructor(
        issuerId: Sha256,
        collectionId: Sha256,
        boxId: Sha256,
        contentRef: Sha256,
        boxState: bigint,
        sealNo: bigint,
        qpsTemplateHash: Sha256,
        owner: PubKey
    ) {
        super(...arguments)
        this.issuerId = issuerId
        this.collectionId = collectionId
        this.boxId = boxId
        this.contentRef = contentRef
        this.boxState = boxState
        this.sealNo = sealNo
        this.qpsTemplateHash = qpsTemplateHash
        this.owner = owner
    }

    /** VAULT-0001 `transfer`, unchanged: state preserved, owner := nextOwner. */
    @method()
    public transfer(sig: Sig, nextOwner: PubKey) {
        assert(this.checkSig(sig, this.owner), 'owner signature required')
        assert(
            this.boxState == 0n || this.boxState == 1n,
            'invalid boxState byte'
        )
        // boxState, sealNo, qpsTemplateHash and contentRef untouched -> preserved in the rebuilt output
        this.owner = nextOwner
        const amount: bigint = this.ctx.utxo.value
        const outputs: ByteString =
            this.buildStateOutput(amount) + this.buildChangeOutput()
        assert(this.ctx.hashOutputs == hash256(outputs), 'hashOutputs mismatch')
    }

    /** VAULT-0001 `open`, unchanged: SEALED -> OPENED, irreversible. */
    @method()
    public open(sig: Sig) {
        assert(this.checkSig(sig, this.owner), 'owner signature required')
        assert(this.boxState == 0n, 'only a sealed box can be opened')
        this.boxState = 1n // SEALED -> OPENED, irreversible: no method clears it
        const amount: bigint = this.ctx.utxo.value
        const outputs: ByteString =
            this.buildStateOutput(amount) + this.buildChangeOutput()
        assert(this.ctx.hashOutputs == hash256(outputs), 'hashOutputs mismatch')
    }

    /**
     * The compiler's state encoding of a non-negative int in the QPS2 state tail:
     * <length byte> <little-endian bytes>, minimal, plus one zero byte when the top byte has
     * its high bit set (so the value reads as positive). Verified against scryptlib's own
     * serialization in classic/vectors.js for every boundary.
     */
    @method()
    private intToMinLE(n: bigint): ByteString {
        let out = toByteString('')
        if (n < 128n) {
            out = toByteString('01') + Utils.toLEUnsigned(n, 1n)
        } else if (n < 32768n) {
            out = toByteString('02') + Utils.toLEUnsigned(n, 2n)
        } else if (n < 8388608n) {
            out = toByteString('03') + Utils.toLEUnsigned(n, 3n)
        } else if (n < 2147483648n) {
            out = toByteString('04') + Utils.toLEUnsigned(n, 4n)
        } else if (n < 549755813888n) {
            out = toByteString('05') + Utils.toLEUnsigned(n, 5n)
        } else if (n < 140737488355328n) {
            out = toByteString('06') + Utils.toLEUnsigned(n, 6n)
        } else if (n < 36028797018963968n) {
            out = toByteString('07') + Utils.toLEUnsigned(n, 7n)
        } else {
            out = toByteString('08') + Utils.toLEUnsigned(n, 8n)
        }
        return out
    }

    /**
     * `upgrade`: spend the Classic box into ONE QPS2 output (continuation form).
     *
     * Layout of the QPS2 lock script (vault/qps2/template.js), byte offsets:
     *   0..36983      code region (ends with the OP_RETURN separator)
     *   117           network, 119 issuerId, 152 collectionId, 185 boxId (the one boxId slot)
     *   217..307      genesis-state literals of the canonical-zero constructor
     *   36984..       state tail: 00 | 20 owner | phase | sealNo | gen | 20 contentRef | price |
     *                 14 sellerHash | state length LE32 | version 00
     * The tail is written below exactly as scryptlib's getNewStateScript writes it.
     */
    @method()
    public upgrade(sig: Sig, qpsScript: ByteString, qpsOwner: Sha256) {
        assert(this.checkSig(sig, this.owner), 'owner signature required')
        assert(
            this.boxState == 0n || this.boxState == 1n,
            'invalid boxState byte'
        )
        assert(this.sealNo >= 1n, 'upgrade: a Classic box has sealNo >= 1')
        assert(
            this.contentRef !=
                toByteString(
                    '0000000000000000000000000000000000000000000000000000000000000000'
                ),
            'upgrade: a Classic box has a content commitment'
        )
        assert(
            qpsOwner !=
                toByteString(
                    '0000000000000000000000000000000000000000000000000000000000000000'
                ),
            'upgrade: the QPS2 owner key ID must be non-zero'
        )

        const QPS_CODE: bigint = 36984n // code region length
        const QPS_ISSUER_AT: bigint = 119n
        const QPS_COLLECTION_AT: bigint = 152n
        const QPS_BOXID_AT: bigint = 185n
        const QPS_GENESIS_AT: bigint = 217n
        const TAIL_AT: bigint = QPS_CODE
        const sealNoBytes: ByteString = this.intToMinLE(this.sealNo)
        const afterSealNo: bigint = TAIL_AT + 36n + len(sealNoBytes)
        // tail = 00 | 20 owner | 01 phase | sealNo | 01 00 (gen) | 20 contentRef | 01 00 (price) |
        //        14 sellerHash | state length LE32 | 00  ->  its length before the last 5 bytes is
        //        (afterSealNo - TAIL_AT) + 2 + 33 + 2 + 21
        const stateLen: bigint = afterSealNo - TAIL_AT + 58n
        // continuation form: code region + a tail of exactly the shape rebuilt below
        assert(
            len(qpsScript) == afterSealNo + 63n,
            'upgrade: QPS2 script length'
        )

        // ---- identity literals of the code region must be this box's own ----
        assert(
            slice(qpsScript, QPS_ISSUER_AT, QPS_ISSUER_AT + 32n) ==
                this.issuerId,
            'upgrade: QPS2 issuerId literal'
        )
        assert(
            slice(qpsScript, QPS_COLLECTION_AT, QPS_COLLECTION_AT + 32n) ==
                this.collectionId,
            'upgrade: QPS2 collectionId literal'
        )
        assert(
            slice(qpsScript, QPS_BOXID_AT, QPS_BOXID_AT + 32n) == this.boxId,
            'upgrade: QPS2 boxId literal'
        )
        // the official-Box rule: the canonical-zero constructor (every genesis-state literal zero):
        // 20 | owner 0 | phase 0 | sealNo 0 | gen 0 | 20 | contentRef 0 | price 0 | 14 | sellerHash 0
        assert(
            slice(qpsScript, QPS_GENESIS_AT, QPS_GENESIS_AT + 91n) ==
                toByteString(
                    '20000000000000000000000000000000000000000000000000000000000000000000000020000000000000000000000000000000000000000000000000000000000000000000140000000000000000000000000000000000000000'
                ),
            'upgrade: QPS2 genesis literals must be canonical zero'
        )
        // ---- template pin: code region with the boxId slot zeroed ----
        assert(
            sha256(
                slice(qpsScript, 0n, QPS_BOXID_AT) +
                    toByteString(
                        '0000000000000000000000000000000000000000000000000000000000000000'
                    ) +
                    slice(qpsScript, QPS_BOXID_AT + 32n, QPS_CODE)
            ) == this.qpsTemplateHash,
            'upgrade: QPS2 template hash'
        )

        // ---- state tail, rebuilt from the Classic state (nothing else may differ) ----
        assert(
            slice(qpsScript, TAIL_AT, TAIL_AT + 36n) ==
                toByteString('0020') +
                    qpsOwner +
                    toByteString('01') +
                    Utils.toLEUnsigned(this.boxState + 1n, 1n),
            'upgrade: QPS2 owner key ID and phase'
        )
        assert(
            slice(qpsScript, TAIL_AT + 36n, afterSealNo) == sealNoBytes,
            'upgrade: sealNo must be carried'
        )
        assert(
            slice(qpsScript, afterSealNo, afterSealNo + 2n) ==
                toByteString('0100'),
            'upgrade: QPS2 gen must be 0'
        )
        assert(
            slice(qpsScript, afterSealNo + 2n, afterSealNo + 35n) ==
                toByteString('20') + this.contentRef,
            'upgrade: contentRef must be carried'
        )
        assert(
            slice(qpsScript, afterSealNo + 35n, len(qpsScript)) ==
                toByteString('010014') +
                    toByteString('0000000000000000000000000000000000000000') +
                    Utils.toLEUnsigned(stateLen, 4n) +
                    toByteString('00'),
            'upgrade: QPS2 Box must be unlisted and the state tail canonical'
        )

        // ---- outputs: exactly the QPS2 Box (whole value) and the declared fee change ----
        const amount: bigint = this.ctx.utxo.value
        const outputs: ByteString =
            Utils.buildOutput(qpsScript, amount) + this.buildChangeOutput()
        assert(this.ctx.hashOutputs == hash256(outputs), 'hashOutputs mismatch')
    }
}
