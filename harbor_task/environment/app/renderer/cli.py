"""命令行入口：python3 -m renderer.cli render --scene <scene.json> --out <dir>"""
import argparse
import sys

from .pipeline import render_to_dir


def build_parser():
    p = argparse.ArgumentParser(prog="renderer.cli", description="rasterlab 软件渲染器")
    sub = p.add_subparsers(dest="command")
    r = sub.add_parser("render", help="渲染一个场景")
    r.add_argument("--scene", required=True)
    r.add_argument("--out", required=True)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command != "render":
        sys.stderr.write("usage: python3 -m renderer.cli render --scene <scene.json> --out <dir>\n")
        return 2
    meta = render_to_dir(args.scene, args.out)
    sys.stdout.write("%s %dx%d %s\n" % (meta["scene"], meta["width"], meta["height"], meta["ppm_sha256"][:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
