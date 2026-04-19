from __future__ import annotations

import argparse
import json

from .live import crawl_url
from .sites import SITE_PARSERS, parse_fixture


def main() -> None:
    parser = argparse.ArgumentParser(prog='carcrawler')
    subparsers = parser.add_subparsers(dest='command', required=True)

    parse_cmd = subparsers.add_parser('parse-fixture', help='Parse a local HTML fixture')
    parse_cmd.add_argument('site', choices=sorted(SITE_PARSERS))
    parse_cmd.add_argument('path')

    crawl_cmd = subparsers.add_parser('crawl', help='Run an optional live Botasaurus crawl')
    crawl_cmd.add_argument('site', choices=sorted(k for k in SITE_PARSERS if k != 'lexus-cpo'))
    crawl_cmd.add_argument('url')

    args = parser.parse_args()
    if args.command == 'parse-fixture':
        payload = parse_fixture(args.site, args.path)
    else:
        payload = crawl_url(args.site, args.url)
    print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
