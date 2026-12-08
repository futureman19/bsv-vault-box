#!/usr/bin/env python3
"""QPS2 cross-language Lamport signer - BoxSV #42, design/issue42/G1.md "Byte contract for G2" and G2.md section 3.

An INDEPENDENT implementation of the G1 signature, written from the spec text with the Python standard
library only. It is not a port of vault/qps2/lib.js: nothing here is shared with the JavaScript signer, so a
signature that the compiled contract accepts in the Script VM (vectors.js, case XLANG) was produced by a second
reading of the specification.

Spec, as implemented here (H = SHA-256, D = H(H(x)), concatenation without text conversions):
  * A Lamport key is 256 ordered pairs of 32-byte secrets. Public elements are H(secret), serialized
    (i,0),(i,1) for i = 0..255. Key ID = H(all 512 public elements).
  * A signature reveals one 32-byte secret per digest bit, MSB first: bit i of the 32-byte digest M is
    bit (7 - i mod 8) of byte i // 8 (the digest read as a big-endian 256-bit integer).
  * M = H(ASCII("BoxSV/QPS2") || 00 || network || boxId32 || generation uint64 LE || action || role
           || target32 || D(preimage)).
  * Secrets of the disposable test keys: H(seed || i as 2 bytes big-endian || 0x00/0x01). NEVER FUND.

Commands (run from vault/qps2/):
  python xlang/sign.py selftest                    internal consistency of this implementation
  python xlang/sign.py key --seed S                {"keyId": ..., "public": [512 hex]} of one disposable key
  python xlang/sign.py sign < request.json         read the request on stdin, write xlang/vectors.json on stdout
  python xlang/sign.py verify xlang/vectors.json   re-verify a vectors file with this implementation alone

Request: {"keys": [{"id": "P1", "seed": "..."}],
          "messages": [{"id": "X1", "key": "P1", "network": 0, "boxId": <hex>, "gen": "0", "action": 1,
                        "role": 0, "target": <hex>, "preimage": <hex>, "expect": "accept", "note": "..."}]}
No network, no funded keys, no node. Offline only.
"""
import hashlib
import json
import platform
import sys

DOMAIN = b"BoxSV/QPS2"


def H(b):
    return hashlib.sha256(b).digest()


def D(b):
    return H(H(b))


class Key:
    """256 ordered pairs of 32-byte secrets; public = H(secret) per element, serialized (i,0),(i,1)."""

    def __init__(self, seed):
        self.seed = seed.encode("utf-8")
        self.secret = [[H(self.seed + i.to_bytes(2, "big") + bytes([b])) for b in (0, 1)] for i in range(256)]
        self.public = [H(self.secret[i][b]) for i in range(256) for b in (0, 1)]
        self.key_id = H(b"".join(self.public))


def bits(digest):
    """Digest bits MSB first: bit i is bit (7 - i mod 8) of byte i // 8."""
    return [(digest[i // 8] >> (7 - (i % 8))) & 1 for i in range(256)]


def message(network, box_id, gen, action, role, target, preimage):
    return H(DOMAIN + b"\x00" + bytes([network]) + box_id + int(gen).to_bytes(8, "little")
             + bytes([action]) + bytes([role]) + target + D(preimage))


def sign(key, digest):
    return [key.secret[i][bit] for i, bit in enumerate(bits(digest))]


def verify(key, digest, sig):
    if len(sig) != 256 or any(len(s) != 32 for s in sig):
        return False
    return all(H(sig[i]) == key.public[2 * i + bit] for i, bit in enumerate(bits(digest)))


def selftest():
    key = Key("boxsv42-g2-xlang-selftest-NEVER-FUND")
    assert len(key.public) == 512 and len(key.key_id) == 32
    # MSB-first order, stated directly: a digest whose first bit is 1 and nothing else reveals secret[0][1]
    one_bit = bytes([0x80]) + bytes(31)
    sig = sign(key, one_bit)
    assert sig[0] == key.secret[0][1] and all(sig[i] == key.secret[i][0] for i in range(1, 256))
    assert verify(key, one_bit, sig)
    # last bit (255) is the low bit of the last byte
    last_bit = bytes(31) + bytes([0x01])
    sig = sign(key, last_bit)
    assert sig[255] == key.secret[255][1] and all(sig[i] == key.secret[i][0] for i in range(255))
    # alternating bytes give alternating pairs
    alt = bytes([0xAA] * 32)
    sig = sign(key, alt)
    assert all(sig[i] == key.secret[i][(i + 1) % 2] for i in range(256))
    # the full message, signed and verified, and rejected after any single change
    m = message(0, H(b"box"), 7, 2, 0, H(b"target"), H(H(b"preimage")))
    sig = sign(key, m)
    assert verify(key, m, sig)
    for other in (message(1, H(b"box"), 7, 2, 0, H(b"target"), H(H(b"preimage"))),
                  message(0, H(b"box"), 8, 2, 0, H(b"target"), H(H(b"preimage"))),
                  message(0, H(b"box"), 7, 3, 0, H(b"target"), H(H(b"preimage"))),
                  message(0, H(b"box"), 7, 2, 1, H(b"target"), H(H(b"preimage"))),
                  message(0, H(b"box"), 7, 2, 0, H(b"other"), H(H(b"preimage"))),
                  message(0, H(b"box"), 7, 2, 0, H(b"target"), H(H(b"other-preimage")))):
        assert not verify(key, other, sig), "a changed field must invalidate the signature"
    bad = list(sig)
    bad[200] = key.secret[200][1 - bits(m)[200]]
    assert not verify(key, m, bad), "a wrong pair element must fail"
    # the message layout, byte for byte, for one fixed input
    fixed = message(0, bytes(32), 0, 0, 0, bytes(32), bytes(4))
    want = H(DOMAIN + b"\x00" + b"\x00" + bytes(32) + bytes(8) + b"\x00" + b"\x00" + bytes(32)
             + D(bytes(4)))
    assert fixed == want
    sys.stderr.write("SELFTEST OK python %s %s: MSB-first order, key id, message layout, 6 changed-field rejections\n"
                     % (platform.python_version(), platform.system()))
    return 0


def cmd_key(seed):
    key = Key(seed)
    sys.stdout.buffer.write((json.dumps({"keyId": key.key_id.hex(), "public": [p.hex() for p in key.public]},
                                        separators=(",", ":")) + "\n").encode("utf-8"))
    return 0


def cmd_sign(request):
    keys = {k["id"]: Key(k["seed"]) for k in request["keys"]}
    vectors = []
    for m in request["messages"]:
        box_id, target, preimage = (bytes.fromhex(m["boxId"]), bytes.fromhex(m["target"]), bytes.fromhex(m["preimage"]))
        assert len(box_id) == 32 and len(target) == 32
        digest = message(m["network"], box_id, m["gen"], m["action"], m["role"], target, preimage)
        key = keys[m["key"]]
        vectors.append({
            "id": m["id"], "key": m["key"], "expect": m["expect"],
            "message": {"network": m["network"], "boxId": m["boxId"], "gen": str(m["gen"]), "action": m["action"],
                        "role": m["role"], "target": m["target"], "preimage": m["preimage"]},
            "M": digest.hex(), "signature": [s.hex() for s in sign(key, digest)],
            "note": m.get("note", ""),
        })
    out = {
        "generator": "vault/qps2/xlang/sign.py (Python standard library, independent of lib.js)",
        "spec": "design/issue42/G1.md byte contract; G2.md section 3 message; MSB-first digest bits",
        "domain": "BoxSV/QPS2",
        "bitOrder": "bit i of M = bit (7 - i mod 8) of byte i // 8 (big-endian reading of the 32 digest bytes)",
        "disclaimer": "disposable deterministic test keys - NEVER FUND",
        "keys": [{"id": k["id"], "seed": k["seed"], "keyId": keys[k["id"]].key_id.hex(),
                  "public": [p.hex() for p in keys[k["id"]].public]} for k in request["keys"]],
        "vectors": vectors,
    }
    sys.stdout.buffer.write((json.dumps(out, indent=1) + "\n").encode("utf-8"))
    return 0


def cmd_verify(path):
    with open(path, "r", encoding="utf-8") as f:
        doc = json.load(f)
    keys = {k["id"]: Key(k["seed"]) for k in doc["keys"]}
    for k in doc["keys"]:
        assert keys[k["id"]].key_id.hex() == k["keyId"], "key id"
        assert [p.hex() for p in keys[k["id"]].public] == k["public"], "public elements"
    good = 0
    for v in doc["vectors"]:
        m = v["message"]
        digest = message(m["network"], bytes.fromhex(m["boxId"]), m["gen"], m["action"], m["role"],
                         bytes.fromhex(m["target"]), bytes.fromhex(m["preimage"]))
        assert digest.hex() == v["M"], "M"
        assert verify(keys[v["key"]], digest, [bytes.fromhex(s) for s in v["signature"]]), "signature"
        good += 1
    sys.stdout.buffer.write(("VERIFY OK %d/%d vectors re-signed and re-verified by sign.py alone\n"
                             % (good, len(doc["vectors"]))).encode("utf-8"))
    return 0


def main(argv):
    if argv[:1] == ["selftest"]:
        return selftest()
    if argv[:1] == ["key"] and len(argv) == 3 and argv[1] == "--seed":
        return cmd_key(argv[2])
    if argv[:1] == ["sign"] and len(argv) == 1:
        return cmd_sign(json.loads(sys.stdin.buffer.read().decode("utf-8")))
    if argv[:1] == ["verify"] and len(argv) == 2:
        return cmd_verify(argv[1])
    sys.stderr.write(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
