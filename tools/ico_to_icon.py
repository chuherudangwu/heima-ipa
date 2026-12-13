"""把 ico 内嵌的 PNG（128x128 RGBA）无损放大到 1024x1024，供 AppIcon 使用。
纯标准库实现，无第三方依赖：PNG 解码（filter 0-4）→ 最近邻整数倍放大 → PNG 编码。
"""
import base64
import struct
import sys
import zlib


def read_png(path):
    b = open(path, "rb").read()
    assert b[:8] == b"\x89PNG\r\n\x1a\n", "not a png"
    pos = 8
    idat = b""
    w = h = bd = ct = inter = None
    while pos < len(b):
        ln = struct.unpack(">I", b[pos:pos + 4])[0]
        typ = b[pos + 4:pos + 8]
        data = b[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if typ == b"IHDR":
            w, h, bd, ct, comp, filt, inter = struct.unpack(">IIBBBBB", data)
        elif typ == b"IDAT":
            idat += data
        elif typ == b"IEND":
            break
    assert bd == 8 and ct == 6 and inter == 0, (bd, ct, inter)
    raw = zlib.decompress(idat)
    bpp = 4
    stride = w * bpp
    out = bytearray()
    prev = bytearray(stride)
    p = 0
    for _ in range(h):
        f = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                bb = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(bb - c), abs(a - c), abs(a + bb - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (bb if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        out += line
        prev = line
    return w, h, bytes(out)


def scale_bilinear(w, h, rgba, W, H):
    """双线性放大：整数最近邻会被 iOS 圆形遮罩放大成块状锯齿，双线性更接近原生图标观感。"""
    out = bytearray(W * H * 4)
    for y in range(H):
        sy = (y + 0.5) / H * h - 0.5
        y0 = int(sy // 1)
        fy = sy - y0
        y0 = min(max(y0, 0), h - 1)
        y1 = min(max(y0 + 1, 0), h - 1)
        for x in range(W):
            sx = (x + 0.5) / W * w - 0.5
            x0 = int(sx // 1)
            fx = sx - x0
            x0 = min(max(x0, 0), w - 1)
            x1 = min(max(x0 + 1, 0), w - 1)
            o = (y * W + x) * 4
            for c in range(4):
                p00 = rgba[(y0 * w + x0) * 4 + c]
                p10 = rgba[(y0 * w + x1) * 4 + c]
                p01 = rgba[(y1 * w + x0) * 4 + c]
                p11 = rgba[(y1 * w + x1) * 4 + c]
                top = p00 + (p10 - p00) * fx
                bot = p01 + (p11 - p01) * fx
                out[o + c] = int(top + (bot - top) * fy + 0.5) & 255
    return W, H, bytes(out)


def write_png(path, w, h, rgba):
    stride = w * 4
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += rgba[y * stride:(y + 1) * stride]

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))
    open(path, "wb").write(png)
    return png


def extract_ico_png(path):
    b = open(path, "rb").read()
    res, typ, cnt = struct.unpack("<HHH", b[:6])
    assert typ == 1, "not a ico"
    best = None
    off = 6
    for _ in range(cnt):
        w, h, cc, resv, planes, bpp, sz, o = struct.unpack("<BBBBHHII", b[off:off + 16])
        off += 16
        w = w or 256
        h = h or 256
        data = b[o:o + sz]
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            if best is None or w * h > best[0]:
                best = (w * h, data)
    assert best, "no embedded png in ico"
    return best[1]


if __name__ == "__main__":
    ico, out_png, out_b64 = sys.argv[1], sys.argv[2], sys.argv[3]
    png = extract_ico_png(ico)
    tmp = out_png + ".src.png"
    open(tmp, "wb").write(png)
    w, h, rgba = read_png(tmp)
    W, H, big = scale_bilinear(w, h, rgba, 1024, 1024)
    final = write_png(out_png, W, H, big)
    open(out_b64, "w").write(base64.b64encode(final).decode("ascii"))
    print("src", w, "x", h, "->", W, "x", H, "png bytes", len(final), "b64", len(base64.b64encode(final)))
