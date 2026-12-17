"""Dexora command line: one entry point for the index, transformations, plans, migration and MCP.

Scope: the project-owned fixture only. Not a security boundary for hostile APKs.
"""
import sys

COMMANDS = {
    'index': ('dexora.index', 'Build, summarize and query the SQLite application index (P1)'),
    'transform': ('dexora.transform', 'Validate and dry-run transformation specs (P2)'),
    'plan': ('dexora.plan', 'Create, approve and apply plans (P3)'),
    'migrate': ('dexora.migrate', 'Cross-version migration benchmark (P5)'),
    'pipeline': ('dexora.pipeline', 'Build, sign and verify the fixture with Android tools (P0/P4/P5)'),
    'mcp': ('dexora.mcp', 'Run the stdio MCP server (P6)'),
}


def usage():
    lines = ['usage: dexora <command> [args]', '', 'commands:']
    lines += [f'  {name:<10} {help_}' for name, (_, help_) in COMMANDS.items()]
    return '\n'.join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ('-h', '--help'):
        print(usage())
        return 0
    if argv[0] == '--version':
        from . import __version__
        print(__version__)
        return 0
    if argv[0] not in COMMANDS:
        print(usage(), file=sys.stderr)
        return 2
    import importlib
    module = importlib.import_module(COMMANDS[argv[0]][0])
    result = module.main(argv[1:])
    return result or 0


if __name__ == '__main__':
    sys.exit(main())
