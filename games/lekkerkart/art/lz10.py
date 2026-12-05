"""GBA/DS BIOS LZ77 ("LZ10") compressor - output is read by swiDecompressLZSSWram()."""
import struct


def compress(data: bytes) -> bytes:
    n = len(data)
    out = bytearray(struct.pack('<I', 0x10 | (n << 8)))
    pos = 0
    table = {}
    while pos < n:
        flag_pos = len(out)
        out.append(0)
        flags = 0
        for bit in range(8):
            if pos >= n:
                break
            best_len, best_dist = 0, 0
            if pos + 3 <= n:
                key = data[pos:pos + 3]
                cands = table.get(key, [])
                for cand in reversed(cands[-48:]):
                    dist = pos - cand
                    if dist > 4096:
                        break
                    if dist < 1:
                        continue
                    L = 0
                    while L < 18 and pos + L < n and data[cand + L] == data[pos + L]:
                        L += 1
                    if L > best_len:
                        best_len, best_dist = L, dist
                        if L == 18:
                            break
            if best_len >= 3:
                flags |= 0x80 >> bit
                d = best_dist - 1
                out.append(((best_len - 3) << 4) | (d >> 8))
                out.append(d & 0xFF)
                step = best_len
            else:
                out.append(data[pos])
                step = 1
            for k in range(step):
                p = pos + k
                if p + 3 <= n:
                    table.setdefault(data[p:p + 3], []).append(p)
            pos += step
        out[flag_pos] = flags
    while len(out) % 4:
        out.append(0)
    return bytes(out)


def decompress(buf: bytes) -> bytes:
    hdr = struct.unpack('<I', buf[:4])[0]
    n = hdr >> 8
    out = bytearray()
    i = 4
    while len(out) < n:
        flags = buf[i]
        i += 1
        for bit in range(8):
            if len(out) >= n:
                break
            if flags & (0x80 >> bit):
                b1, b2 = buf[i], buf[i + 1]
                i += 2
                L = (b1 >> 4) + 3
                d = ((b1 & 15) << 8 | b2) + 1
                for _ in range(L):
                    out.append(out[-d])
            else:
                out.append(buf[i])
                i += 1
    return bytes(out)
