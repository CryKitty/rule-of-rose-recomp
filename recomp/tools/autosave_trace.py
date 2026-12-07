#!/usr/bin/env python3
"""Select autosave trace windows from a game log in capture order."""
import argparse
import re
import sys


EVENTS = {
    'MCSERV write': '[mc] write ',
    'MCSERV open': '[mc] open ',
    'MCSERV rename': '[mc] rename ',
    'MCSERV getdir': '[mc] getdir ',
    'MCSERV read': '[mc] read ',
    'FILEIO open': '[fileio] open ',
}


def windows(lines):
    marker = prefix = None
    calls = []
    for line in lines:
        line = line.rstrip()
        if line.startswith('[autosave-trace] ') and ' calls=' in line:
            event = line.removeprefix('[autosave-trace] ').partition(' now=')[0]
            prefix = EVENTS.get(event)
            marker, calls = line, []
        elif marker and line.startswith('[autosave-call '):
            calls.append(line)
        elif prefix and line.startswith(prefix):
            yield marker, line, calls
            marker = prefix = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log')
    parser.add_argument('--event', default=r'^\[mc\] write|^\[fileio\].*[/\\]DATA[/\\]SEQ_ENG[/\\]',
                        help='case-insensitive regex for the I/O event line')
    args = parser.parse_args()
    event = re.compile(args.event, re.IGNORECASE)
    found = False
    with open(args.log, encoding='utf-8', errors='replace') as log:
        for marker, line, calls in windows(log):
            if event.search(line):
                print(line, marker, *calls, sep='\n')
                found = True
    if not found:
        print('No matching traced I/O events', file=sys.stderr)
    return 0 if found else 1


if __name__ == '__main__':
    sys.exit(main())
