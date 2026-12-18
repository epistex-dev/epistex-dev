#!/usr/bin/env python3
"""Fails when the Setup section names a version: the SVGs (assets/editorial/setup-*) and the Setup alt text in README.md
must hold no version-like number (digits with a dot, such as 4.9.3 or 26.04) and no kernel string ("Linux 7.x", "-cachyos").
Hardware numbers (14700, 20, 28) are allowed.

Usage: python3 tools/editorial/check_setup_versions.py [repo root]   (stdlib only)
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VERSION = re.compile(r'\d+\.\d+|linux \d|\d-cachyos')


def main(root):
    failed = 0

    def read(path):
        return open(os.path.join(root, path), encoding='utf-8').read()

    setup = [('README.md', m) for m in re.findall(r'alt="(Setup\.[^"]*)"', read('README.md'))]
    for path in sorted(glob.glob(os.path.join(root, 'assets/editorial/setup-*.svg'))):
        f = os.path.relpath(path, root)
        setup += [(f, t) for t in re.findall(r'>([^<>]+)<', read(f))]
    if len(setup) < 2:
        print('FAIL no Setup text found to check for versions')
        return 1
    for f, text in setup:
        found = VERSION.search(text.lower())
        if found:
            print(f'FAIL {f} holds a version in the Setup text: "{found.group(0)}" in "{text[:60]}"')
            failed += 1
    print(f'{len(setup)} Setup texts checked for versions, {failed} failing')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ROOT))
