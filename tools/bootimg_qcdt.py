"""Inspect an Android boot.img with an appended Qualcomm QCDT device-tree table.

Usage: python3 -I bootimg_qcdt.py <boot.img> [<out_dir_for_dtbs>]
Read-only on the input; optionally writes each DTB to out_dir.
"""
import os
import struct
import sys


def u32le(b, o):
    return struct.unpack_from("<I", b, o)[0]


def u32be(b, o):
    return struct.unpack_from(">I", b, o)[0]


def pages(n, ps):
    return (n + ps - 1) // ps * ps


def parse_fdt(blob):
    """Return {path: {prop: bytes}} for the root node and a few interesting nodes."""
    if u32be(blob, 0) != 0xD00DFEED:
        return None
    off_struct = u32be(blob, 8)
    off_strings = u32be(blob, 12)
    o = off_struct
    path = []
    nodes = {}
    while True:
        tok = u32be(blob, o)
        o += 4
        if tok == 1:  # BEGIN_NODE
            end = blob.index(b"\0", o)
            name = blob[o:end].decode(errors="replace")
            o = (end + 4) & ~3
            path.append(name)
            nodes.setdefault("/".join(path) or "/", {})
        elif tok == 2:  # END_NODE
            path.pop()
        elif tok == 3:  # PROP
            ln = u32be(blob, o)
            nameoff = u32be(blob, o + 4)
            o += 8
            val = blob[o:o + ln]
            o = (o + ln + 3) & ~3
            pend = blob.index(b"\0", off_strings + nameoff)
            pname = blob[off_strings + nameoff:pend].decode(errors="replace")
            nodes.setdefault("/".join(path) or "/", {})[pname] = val
        elif tok == 4:  # NOP
            continue
        elif tok == 9:  # END
            break
        else:
            raise ValueError("bad FDT token %d at %d" % (tok, o))
    return nodes


def cells(v):
    return [u32be(v, i) for i in range(0, len(v) - len(v) % 4, 4)]


def text(v):
    return v.rstrip(b"\0").replace(b"\0", b" | ").decode(errors="replace")


def main():
    path = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else None
    b = open(path, "rb").read()
    assert b[:8] == b"ANDROID!", "not an Android boot image"
    ksz, kaddr, rsz, raddr, ssz, saddr, tags, ps, dtsz = struct.unpack_from("<9I", b, 8)
    name = b[48:64].rstrip(b"\0").decode(errors="replace")
    cmdline = b[64:64 + 512].rstrip(b"\0").decode(errors="replace")
    print("page_size=%d kernel=%d ramdisk=%d second=%d dt=%d" % (ps, ksz, rsz, ssz, dtsz))
    print("kernel_addr=0x%x ramdisk_addr=0x%x tags_addr=0x%x name=%r" % (kaddr, raddr, tags, name))
    print("cmdline:", cmdline)
    dt_off = ps + pages(ksz, ps) + pages(rsz, ps) + pages(ssz, ps)
    dt = b[dt_off:dt_off + dtsz]
    if dt[:4] != b"QCDT":
        print("no QCDT at 0x%x (got %r)" % (dt_off, dt[:4]))
        return
    ver, n = u32le(dt, 4), u32le(dt, 8)
    ent_words = {1: 5, 2: 6, 3: 10}[ver]
    print("QCDT version=%d entries=%d" % (ver, n))
    seen = {}
    for i in range(n):
        w = [u32le(dt, 12 + (i * ent_words + j) * 4) for j in range(ent_words)]
        off, size = w[-2], w[-1]
        print("entry %2d: ids=%s off=0x%x size=%d" % (i, [hex(x) for x in w[:-2]], off, size))
        if off in seen:
            continue
        seen[off] = True
        blob = dt[off:off + size]
        nodes = parse_fdt(blob)
        if nodes is None:
            print("   (not an FDT)")
            continue
        root = nodes.get("/", {})
        print("   model:", text(root.get("model", b"")))
        if "qcom,board-id" in root:
            print("   qcom,board-id:", cells(root["qcom,board-id"]))
        if "qcom,msm-id" in root:
            print("   qcom,msm-id:", cells(root["qcom,msm-id"]))
        for p, props in nodes.items():
            if p.endswith("huawei_fac_info"):
                for k in ("fac,product_name", "fac,hardware_ver", "fac,software_ver"):
                    if k in props:
                        print("   %s: %s" % (k, text(props[k])))
        panels = sorted({p.split("/")[-1] for p, props in nodes.items()
                         if "qcom,mdss-dsi-panel-name" in props})
        print("   panels:", panels)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, "dtb-%02d.dtb" % i), "wb") as f:
                f.write(blob)


if __name__ == "__main__":
    main()
