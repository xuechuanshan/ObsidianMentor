#!/usr/bin/env python3
"""ObsidianMentor 命令行入口：python mentor.py <子命令>。"""
import sys

from mentor.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
