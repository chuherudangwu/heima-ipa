#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把一个「WebView 壳」型 IPA 换成自己的网页，产出可交付 全能签 的未签名 IPA。
不需要 Mac，不需要编译。

用法:
  1) 看壳结构:
     python repack_ipa.py inspect --ipa shell.ipa

  2) 换页出包:
     python repack_ipa.py build --ipa shell.ipa --www ../Resources/www \
        --out 黑马竞价.ipa --name 黑马竞价 --bundleid com.zhudong.heima --version 1.0

要求: 壳的二进制定位到 www/index.html（绝大多数网页壳都是这个约定）。
"""
import argparse
import os
import plistlib
import re
import shutil
import sys
import zipfile

APP_RE = re.compile(r'^Payload/[^/]+\.app/')


def app_prefix(infos):
    for item in infos:
        n = getattr(item, "filename", item)
        m = re.match(r'^(Payload/[^/]+\.app)/', n)
        if m:
            return m.group(1) + "/"
    return None


def load_plist(data):
    return plistlib.loads(data)


def dump_plist(obj):
    return plistlib.dumps(obj, fmt=plistlib.FMT_BINARY, sort_keys=False)


def cmd_inspect(args):
    with zipfile.ZipFile(args.ipa) as z:
        infos = z.infolist()
    prefix = app_prefix(infos)
    if not prefix:
        print("这不是标准 IPA: 缺少 Payload/*.app/")
        return 1
    print("App 目录: %s" % prefix)
    names = [i.filename for i in infos]
    exe = None
    info_data = None
    for n in names:
        if n == prefix + "Info.plist":
            with zipfile.ZipFile(args.ipa) as z:
                info_data = z.read(n)
    if info_data:
        pl = load_plist(info_data)
        exe = pl.get("CFBundleExecutable")
        print("CFBundleExecutable: %s" % exe)
        print("CFBundleIdentifier: %s" % pl.get("CFBundleIdentifier"))
        print("MinimumOSVersion: %s" % pl.get("MinimumOSVersion"))
    print("二进制: %s" % ("存在" if exe and (prefix + exe) in names else "缺失"))
    www = [n for n in names if n.startswith(prefix + "www/")]
    print("www 资源: %s" % ("%d 个文件" % len(www) if www else "无"))
    for n in www[:20]:
        print("   " + n[len(prefix):])
    sigs = [n for n in names if "_CodeSignature" in n]
    print("_CodeSignature: %d 项（打包时会清掉，交给签名工具重建）" % len(sigs))
    if www and (prefix + "www/index.html") in names:
        print("结论: 可直接换页 —— 该壳按 www/index.html 加载。")
    else:
        print("结论: 该壳没有 www/index.html，需换一个按 www/index.html 加载的网页壳。")
    return 0


def cmd_build(args):
    www_dir = os.path.abspath(args.www)
    entry = os.path.join(www_dir, "index.html")
    if not os.path.isfile(entry):
        print("网页目录里没有 index.html: %s" % entry)
        return 1

    with zipfile.ZipFile(args.ipa) as z:
        infos = z.infolist()
        prefix = app_prefix(infos)
        if not prefix:
            print("这不是标准 IPA: 缺少 Payload/*.app/")
            return 1
        names = [i.filename for i in infos]
        if (prefix + "www/index.html") not in names:
            print("模板壳不含 www/index.html，无法按约定换页。先跑 inspect 换壳。")
            return 1

        info_name = prefix + "Info.plist"
        plist = load_plist(z.read(info_name))

        out_path = args.out
        tmp_path = out_path + ".tmp"
        with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as out:
            for item in infos:
                n = item.filename
                if item.is_dir():
                    continue
                if n.startswith(prefix + "www/"):
                    continue
                if n.startswith(prefix + "_CodeSignature/"):
                    continue
                if n == prefix + "embedded.mobileprovision":
                    continue
                if n == info_name:
                    continue
                out.writestr(item, z.read(n))

            count = 0
            for root, _dirs, files in os.walk(www_dir):
                for f in files:
                    full = os.path.join(root, f)
                    rel = os.path.relpath(full, www_dir).replace("\\", "/")
                    out.write(full, prefix + "www/" + rel)
                    count += 1

            plist["CFBundleIdentifier"] = args.bundleid
            plist["CFBundleDisplayName"] = args.name
            plist["CFBundleName"] = args.name
            if args.version:
                plist["CFBundleShortVersionString"] = args.version
                plist["CFBundleVersion"] = args.build or "1"
            ats = plist.setdefault("NSAppTransportSecurity", {})
            ats["NSAllowsArbitraryLoads"] = True
            ats["NSAllowsLocalNetworking"] = True
            plist["ITSAppUsesNonExemptEncryption"] = False
            out.writestr(info_name, dump_plist(plist))

    os.replace(tmp_path, out_path)
    size = os.path.getsize(out_path) / 1024.0 / 1024.0
    print("完成: %s (%.2f MB, 网页文件 %d 个)" % (out_path, size, count))
    print("下一步: 传到手机 → 全能签 导入 → 选证书签名安装")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("inspect")
    a.add_argument("--ipa", required=True)
    a.set_defaults(func=cmd_inspect)

    b = sub.add_parser("build")
    b.add_argument("--ipa", required=True)
    b.add_argument("--www", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--name", default="黑马竞价")
    b.add_argument("--bundleid", default="com.zhudong.wzw")
    b.add_argument("--version", default="2.3")
    b.add_argument("--build", default="1")
    b.set_defaults(func=cmd_build)

    args = ap.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
