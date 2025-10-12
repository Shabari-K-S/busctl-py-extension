#!/usr/bin/env python3
"""
Complete busctl replacement in Python
This script provides all the functionality from the bash aliases
Usage: Install to ~/bin/busctl.py and source the companion shell file
"""

import subprocess
import sys
import os
import re
import time
import argparse
from typing import List, Optional, Tuple, Dict
from datetime import datetime


class BusCtl:
    """Complete D-Bus busctl wrapper in Python"""

    def __init__(self, user=False, verbose=False):
        self.user = user
        self.verbose = verbose or os.getenv('BUSCTL_VERBOSE', '0') == '1'
        self.base_flags = ['--user'] if user else []

    def _run(self, cmd: List[str], check=True, capture=True) -> subprocess.CompletedProcess:
        """Execute busctl command"""
        full_cmd = ['busctl'] + self.base_flags + cmd
        if self.verbose:
            print(f"→ {' '.join(full_cmd)}", file=sys.stderr)

        if capture:
            return subprocess.run(full_cmd, capture_output=True, text=True, check=check)
        else:
            return subprocess.run(full_cmd, check=check)

    def _auto_path(self, service: str) -> str:
        """Auto-generate path from service name"""
        if service.startswith('/'):
            return service
        return '/' + service.replace('.', '/')

    def _parse_flags(self, args: List[str]) -> Tuple[List[str], List[str]]:
        """Parse common busctl flags from arguments"""
        flags = []
        remaining = []
        i = 0

        while i < len(args):
            arg = args[i]
            if arg in ['--no-pager', '--no-legend', '--verbose', '-v', '--quiet', '-q',
                      '--full', '-l', '--xml-interface', '--list', '--unique', '--acquired',
                      '--activatable', '--show-machine']:
                flags.append(arg)
            elif arg.startswith('--expect-reply=') or arg.startswith('--timeout=') or \
                 arg.startswith('--json=') or arg.startswith('--match=') or \
                 arg.startswith('--size=') or arg.startswith('--destination='):
                flags.append(arg)
            elif arg in ['-j']:
                flags.append(arg)
            else:
                remaining.append(arg)
            i += 1

        return flags, remaining

    # ============================================
    # List Commands
    # ============================================

    def list_services(self, flags: List[str] = None) -> str:
        """List D-Bus services"""
        cmd = ['list']
        if flags:
            cmd.extend(flags)
        result = self._run(cmd)
        return result.stdout

    # ============================================
    # Introspect
    # ============================================

    def introspect(self, service: str, path: Optional[str] = None,
                   interface: Optional[str] = None, flags: List[str] = None) -> str:
        """Introspect service"""
        if path is None:
            path = self._auto_path(service)

        cmd = ['introspect', service, path]
        if flags:
            cmd.extend(flags)
        if interface:
            cmd.append(interface)

        result = self._run(cmd)
        return result.stdout

    # ============================================
    # Tree
    # ============================================

    def tree(self, service: Optional[str] = None, flags: List[str] = None) -> str:
        """Show service tree"""
        cmd = ['tree']
        if flags:
            cmd.extend(flags)
        if service:
            cmd.append(service)

        result = self._run(cmd)
        return result.stdout

    # ============================================
    # Status
    # ============================================

    def status(self, service: str, flags: List[str] = None) -> str:
        """Get service status"""
        cmd = ['status', service]
        if flags:
            cmd.extend(flags)
        result = self._run(cmd)
        return result.stdout

    # ============================================
    # Monitor
    # ============================================

    def monitor(self, services: List[str] = None, flags: List[str] = None):
        """Monitor bus messages (interactive)"""
        cmd = ['monitor']
        if flags:
            cmd.extend(flags)
        if services:
            cmd.extend(services)

        print("Monitoring bus (Ctrl+C to stop)...")
        self._run(cmd, capture=False)

    # ============================================
    # Capture
    # ============================================

    def capture(self, services: List[str] = None, flags: List[str] = None):
        """Capture bus messages to pcap (interactive)"""
        cmd = ['capture']
        if flags:
            cmd.extend(flags)
        if services:
            cmd.extend(services)

        print("Capturing bus messages to pcap (Ctrl+C to stop)...")
        self._run(cmd, capture=False)

    # ============================================
    # Call Method
    # ============================================

    def call(self, service: str, interface: str, method: str,
             path: Optional[str] = None, signature: str = '',
             args: List[str] = None, flags: List[str] = None) -> str:
        """Call D-Bus method"""
        if path is None:
            path = self._auto_path(service)

        cmd = ['call']
        if flags:
            cmd.extend(flags)

        cmd.extend([service, path, interface, method])
        if signature:
            cmd.append(signature)
        if args:
            cmd.extend(args)

        result = self._run(cmd)
        return result.stdout

    # ============================================
    # Properties
    # ============================================

    def get_property(self, service: str, interface: str,
                     property_name: str, path: Optional[str] = None,
                     flags: List[str] = None) -> str:
        """Get property value"""
        if path is None:
            path = self._auto_path(service)

        cmd = ['get-property']
        if flags:
            cmd.extend(flags)
        cmd.extend([service, path, interface, property_name])

        result = self._run(cmd)
        return result.stdout.strip()

    def set_property(self, service: str, interface: str,
                     property_name: str, signature: str, value: str,
                     path: Optional[str] = None, flags: List[str] = None) -> str:
        """Set property value"""
        if path is None:
            path = self._auto_path(service)

        cmd = ['set-property']
        if flags:
            cmd.extend(flags)
        cmd.extend([service, path, interface, property_name, signature, value])

        result = self._run(cmd)
        return result.stdout

    def get_all_properties(self, service: str, interface: str,
                          path: Optional[str] = None) -> Dict[str, str]:
        """Get all property values for an interface using introspection"""
        if path is None:
            path = self._auto_path(service)

        introspection = self.introspect(service, path)
        result = {}

        for line in introspection.split('\n'):
            if re.match(r'^\.\S+\s+property', line) and interface in line:
                parts = line.split()
                if len(parts) >= 3:
                    prop_name = parts[2]
                    try:
                        value = self.get_property(service, interface, prop_name, path)
                        result[prop_name] = value
                    except:
                        result[prop_name] = "N/A"

        return result

    # ============================================
    # Emit Signal
    # ============================================

    def emit(self, path: str, interface: str, signal: str,
             signature: str = '', args: List[str] = None,
             flags: List[str] = None) -> str:
        """Emit signal"""
        cmd = ['emit']
        if flags:
            cmd.extend(flags)
        cmd.extend([path, interface, signal])
        if signature:
            cmd.append(signature)
        if args:
            cmd.extend(args)

        result = self._run(cmd)
        return result.stdout

    # ============================================
    # Helper Functions
    # ============================================

    def get_methods(self, service: str, path: Optional[str] = None) -> List[Tuple[str, str]]:
        """Get all methods for a service"""
        introspection = self.introspect(service, path)
        methods = []
        for line in introspection.split('\n'):
            if re.match(r'^\.\S+\s+method', line):
                parts = line.split()
                if len(parts) >= 3:
                    methods.append((parts[0], parts[2]))
        return methods

    def get_properties(self, service: str, path: Optional[str] = None) -> List[Tuple[str, str]]:
        """Get all properties for a service"""
        introspection = self.introspect(service, path)
        properties = []
        for line in introspection.split('\n'):
            if re.match(r'^\.\S+\s+property', line):
                parts = line.split()
                if len(parts) >= 3:
                    properties.append((parts[0], parts[2]))
        return properties

    def get_signals(self, service: str, path: Optional[str] = None) -> List[Tuple[str, str]]:
        """Get all signals for a service"""
        introspection = self.introspect(service, path)
        signals = []
        for line in introspection.split('\n'):
            if re.match(r'^\.\S+\s+signal', line):
                parts = line.split()
                if len(parts) >= 3:
                    signals.append((parts[0], parts[2]))
        return signals

    def find(self, pattern: str, both=True) -> Dict[str, List[str]]:
        """Search for services matching pattern"""
        results = {'system': [], 'user': []}

        if both or not self.user:
            system_bus = BusCtl(user=False, verbose=self.verbose)
            output = system_bus.list_services()
            all_services = [line.split()[0] for line in output.strip().split('\n') if line]
            results['system'] = [s for s in all_services if re.search(pattern, s, re.I)]

        if both or self.user:
            user_bus = BusCtl(user=True, verbose=self.verbose)
            output = user_bus.list_services()
            all_services = [line.split()[0] for line in output.strip().split('\n') if line]
            results['user'] = [s for s in all_services if re.search(pattern, s, re.I)]

        return results

    def check(self, service: str) -> Dict[str, bool]:
        """Check if service exists on system/user bus"""
        results = {'system': False, 'user': False}

        try:
            system_bus = BusCtl(user=False, verbose=False)
            output = system_bus.list_services()
            services = [line.split()[0] for line in output.strip().split('\n') if line]
            results['system'] = service in services
        except:
            pass

        try:
            user_bus = BusCtl(user=True, verbose=False)
            output = user_bus.list_services()
            services = [line.split()[0] for line in output.strip().split('\n') if line]
            results['user'] = service in services
        except:
            pass

        return results

    def explore(self, service: str) -> Dict:
        """Explore service and return all information"""
        path = self._auto_path(service)

        paths_output = self.tree(service, flags=['--list'])
        paths = [p for p in paths_output.split('\n') if p]

        return {
            'service': service,
            'path': path,
            'paths': paths,
            'methods': self.get_methods(service, path),
            'properties': self.get_properties(service, path),
            'signals': self.get_signals(service, path)
        }

    def watch(self, service: str, interface: str, property_name: str,
              interval: float = 1.0, path: Optional[str] = None):
        """Watch property changes"""
        if path is None:
            path = self._auto_path(service)

        print(f"Watching {service} -> {interface}.{property_name} (every {interval}s, Ctrl+C to stop)")
        print()

        try:
            while True:
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                try:
                    value = self.get_property(service, interface, property_name, path)
                    print(f"{timestamp}: {value}")
                except Exception as e:
                    print(f"{timestamp}: Error - {e}")
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\nStopped")

    def batch_call(self, interface: str, method: str, services: List[str],
                   signature: str = '', args: List[str] = None):
        """Batch call method on multiple services"""
        for service in services:
            print(f"=== {service} ===")
            try:
                result = self.call(service, interface, method,
                                 signature=signature, args=args)
                print(result)
            except Exception as e:
                print(f"Error: {e}")
            print()


def main():
    parser = argparse.ArgumentParser(description='Complete busctl Python replacement')
    parser.add_argument('--user', '-u', action='store_true', help='Use user bus')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # list / ls / bls
    list_parser = subparsers.add_parser('list', aliases=['ls'], help='List services')
    list_parser.add_argument('flags', nargs='*', help='Additional busctl flags')
    # Add known busctl flags as optional arguments
    list_parser.add_argument('--acquired', action='store_true', help='Show acquired names')
    list_parser.add_argument('--unique', action='store_true', help='Show unique names')
    list_parser.add_argument('--activatable', action='store_true', help='Show activatable names')
    list_parser.add_argument('--show-machine', action='store_true', help='Show machine column')
    list_parser.add_argument('--no-legend', action='store_true', help='No legend')
    list_parser.add_argument('--no-pager', action='store_true', help='No pager')
    list_parser.add_argument('--full', '-l', action='store_true', help='Full output')

    # introspect / i / bi
    intro_parser = subparsers.add_parser('introspect', aliases=['i'], help='Introspect service')
    intro_parser.add_argument('service')
    intro_parser.add_argument('path', nargs='?')
    intro_parser.add_argument('interface', nargs='?')
    intro_parser.add_argument('flags', nargs='*', help='Additional flags')
    intro_parser.add_argument('--xml-interface', action='store_true', help='XML output')
    intro_parser.add_argument('--no-legend', action='store_true', help='No legend')
    intro_parser.add_argument('--no-pager', action='store_true', help='No pager')
    intro_parser.add_argument('--full', '-l', action='store_true', help='Full output')

    # tree / bt
    tree_parser = subparsers.add_parser('tree', help='Show tree')
    tree_parser.add_argument('service', nargs='?')
    tree_parser.add_argument('flags', nargs='*', help='Additional flags')
    tree_parser.add_argument('--list', action='store_true', help='List format')
    tree_parser.add_argument('--no-legend', action='store_true', help='No legend')
    tree_parser.add_argument('--no-pager', action='store_true', help='No pager')

    # status / bst
    status_parser = subparsers.add_parser('status', help='Show status')
    status_parser.add_argument('service')
    status_parser.add_argument('flags', nargs='*', help='Additional flags')

    # monitor / bmon
    mon_parser = subparsers.add_parser('monitor', help='Monitor bus')
    mon_parser.add_argument('args', nargs='*', help='Services and flags')
    mon_parser.add_argument('--match', type=str, help='Match expression')

    # capture / bcap
    cap_parser = subparsers.add_parser('capture', help='Capture to pcap')
    cap_parser.add_argument('args', nargs='*', help='Services and flags')
    cap_parser.add_argument('--size', type=str, help='Size limit')

    # call / bcall
    call_parser = subparsers.add_parser('call', help='Call method')
    call_parser.add_argument('service')
    call_parser.add_argument('interface')
    call_parser.add_argument('method')
    call_parser.add_argument('args', nargs='*', help='[path] [signature] [args...] and flags')
    call_parser.add_argument('--expect-reply', type=str, help='Expect reply (yes/no)')
    call_parser.add_argument('--timeout', type=str, help='Timeout in seconds')
    call_parser.add_argument('--quiet', '-q', action='store_true', help='Quiet output')
    call_parser.add_argument('--json', '-j', type=str, help='JSON output format')

    # get / bget
    get_parser = subparsers.add_parser('get', help='Get property')
    get_parser.add_argument('service')
    get_parser.add_argument('interface')
    get_parser.add_argument('property')
    get_parser.add_argument('args', nargs='*', help='[path] and flags')
    get_parser.add_argument('--json', '-j', type=str, help='JSON output format')
    get_parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    # set / bset
    set_parser = subparsers.add_parser('set', help='Set property')
    set_parser.add_argument('service')
    set_parser.add_argument('interface')
    set_parser.add_argument('property')
    set_parser.add_argument('signature')
    set_parser.add_argument('value')
    set_parser.add_argument('args', nargs='*', help='[path] and flags')

    # getall / bgetall
    getall_parser = subparsers.add_parser('getall', help='Get all properties')
    getall_parser.add_argument('service')
    getall_parser.add_argument('interface')
    getall_parser.add_argument('path', nargs='?')

    # emit / bemit
    emit_parser = subparsers.add_parser('emit', help='Emit signal')
    emit_parser.add_argument('path')
    emit_parser.add_argument('interface')
    emit_parser.add_argument('signal')
    emit_parser.add_argument('args', nargs='*', help='[signature] [args...] and flags')

    # methods / bmethods
    methods_parser = subparsers.add_parser('methods', help='List methods')
    methods_parser.add_argument('service')
    methods_parser.add_argument('path', nargs='?')

    # properties / props / bprops
    props_parser = subparsers.add_parser('properties', aliases=['props'], help='List properties')
    props_parser.add_argument('service')
    props_parser.add_argument('path', nargs='?')

    # signals / bsignals
    sigs_parser = subparsers.add_parser('signals', help='List signals')
    sigs_parser.add_argument('service')
    sigs_parser.add_argument('path', nargs='?')

    # find / bfind
    find_parser = subparsers.add_parser('find', help='Find services')
    find_parser.add_argument('pattern')
    find_parser.add_argument('--both', action='store_true', default=False)
    find_parser.add_argument('--system', action='store_true')
    find_parser.add_argument('--user-only', action='store_true', dest='user_only')

    # check / bcheck
    check_parser = subparsers.add_parser('check', help='Check service existence')
    check_parser.add_argument('service')

    # explore / bexplore
    explore_parser = subparsers.add_parser('explore', help='Explore service')
    explore_parser.add_argument('service')

    # watch / bwatch
    watch_parser = subparsers.add_parser('watch', help='Watch property changes')
    watch_parser.add_argument('service')
    watch_parser.add_argument('interface')
    watch_parser.add_argument('property')
    watch_parser.add_argument('interval', nargs='?', type=float, default=1.0)
    watch_parser.add_argument('path', nargs='?')

    # batch / bbatch
    batch_parser = subparsers.add_parser('batch', help='Batch call')
    batch_parser.add_argument('interface')
    batch_parser.add_argument('method')
    batch_parser.add_argument('services', nargs='+', help='List of services (use -- before signature/args)')
    batch_parser.add_argument('args', nargs='*', help='[signature] [args...]')

    # all / ball
    subparsers.add_parser('all', help='Show all services (system + user)')

    # well / bwell
    subparsers.add_parser('well', help='Show well-known names')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    bus = BusCtl(user=args.user, verbose=args.verbose)

    try:
        if args.command in ['list', 'ls']:
            # Build flags from parsed arguments
            flags = []
            if hasattr(args, 'acquired') and args.acquired:
                flags.append('--acquired')
            if hasattr(args, 'unique') and args.unique:
                flags.append('--unique')
            if hasattr(args, 'activatable') and args.activatable:
                flags.append('--activatable')
            if hasattr(args, 'show_machine') and args.show_machine:
                flags.append('--show-machine')
            if hasattr(args, 'no_legend') and args.no_legend:
                flags.append('--no-legend')
            if hasattr(args, 'no_pager') and args.no_pager:
                flags.append('--no-pager')
            if hasattr(args, 'full') and args.full:
                flags.append('--full')
            # Add any additional flags from positional args
            if args.flags:
                flags.extend(args.flags)
            print(bus.list_services(flags=flags), end='')

        elif args.command in ['introspect', 'i']:
            # Build flags from parsed arguments
            flags = []
            if hasattr(args, 'xml_interface') and args.xml_interface:
                flags.append('--xml-interface')
            if hasattr(args, 'no_legend') and args.no_legend:
                flags.append('--no-legend')
            if hasattr(args, 'no_pager') and args.no_pager:
                flags.append('--no-pager')
            if hasattr(args, 'full') and args.full:
                flags.append('--full')
            # Add any additional flags from positional args
            extra_flags, remaining = bus._parse_flags(args.flags)
            flags.extend(extra_flags)
            # If interface wasn't provided as positional, check remaining
            interface = args.interface
            if not interface and remaining:
                interface = remaining[0]
            print(bus.introspect(args.service, args.path, interface=interface, flags=flags), end='')

        elif args.command == 'tree':
            flags, remaining = bus._parse_flags(args.flags)
            print(bus.tree(args.service, flags=flags), end='')

        elif args.command == 'status':
            flags, remaining = bus._parse_flags(args.flags)
            print(bus.status(args.service, flags=flags), end='')

        elif args.command == 'monitor':
            # Separate flags from services
            flags, services = bus._parse_flags(args.args)
            bus.monitor(services, flags=flags)

        elif args.command == 'capture':
            # Separate flags from services
            flags, services = bus._parse_flags(args.args)
            bus.capture(services, flags=flags)

        elif args.command == 'call':
            # Parse args: could be [path] [sig] [args...] or [sig] [args...]
            path = None
            signature = ''
            call_args = []

            flags, rest = bus._parse_flags(args.args)

            if rest and rest[0].startswith('/'):
                path = rest[0]
                rest = rest[1:]

            if rest:
                signature = rest[0]
                rest = rest[1:]

            if rest:
                call_args = rest

            result = bus.call(args.service, args.interface, args.method,
                            path=path, signature=signature, args=call_args, flags=flags)
            print(result, end='')

        elif args.command == 'get':
            flags, rest = bus._parse_flags(args.args)
            path = rest[0] if rest and rest[0].startswith('/') else None
            result = bus.get_property(args.service, args.interface,
                                     args.property, path=path, flags=flags)
            print(result)

        elif args.command == 'set':
            flags, rest = bus._parse_flags(args.args)
            path = rest[0] if rest and rest[0].startswith('/') else None
            result = bus.set_property(args.service, args.interface,
                                     args.property, args.signature,
                                     args.value, path=path, flags=flags)
            print(result, end='')

        elif args.command == 'getall':
            props = bus.get_all_properties(args.service, args.interface, args.path)
            for prop, value in props.items():
                print(f"{prop} = {value}")

        elif args.command == 'emit':
            flags, rest = bus._parse_flags(args.args)
            signature = rest[0] if rest else ''
            emit_args = rest[1:] if len(rest) > 1 else []
            result = bus.emit(args.path, args.interface, args.signal,
                            signature=signature, args=emit_args, flags=flags)
            print(result, end='')

        elif args.command == 'methods':
            methods = bus.get_methods(args.service, args.path)
            print(f"Methods for {args.service}:")
            for iface, method in methods:
                print(f"  {iface}.{method}")

        elif args.command in ['properties', 'props']:
            properties = bus.get_properties(args.service, args.path)
            print(f"Properties for {args.service}:")
            for iface, prop in properties:
                print(f"  {iface}.{prop}")

        elif args.command == 'signals':
            signals = bus.get_signals(args.service, args.path)
            print(f"Signals for {args.service}:")
            for iface, signal in signals:
                print(f"  {iface}.{signal}")

        elif args.command == 'find':
            # Determine search scope
            both = args.both or (not args.system and not args.user_only)
            if args.user_only:
                both = False
                bus.user = True

            results = bus.find(args.pattern, both=both)
            if results['system']:
                print("=== System Bus ===")
                for service in results['system']:
                    print(f"  {service}")
            if results['user']:
                if results['system']:
                    print()
                print("=== User Bus ===")
                for service in results['user']:
                    print(f"  {service}")

        elif args.command == 'check':
            results = bus.check(args.service)
            print(f"System bus: {'✓ Found' if results['system'] else '✗ Not found'}")
            print(f"User bus:   {'✓ Found' if results['user'] else '✗ Not found'}")

        elif args.command == 'explore':
            info = bus.explore(args.service)
            print("=" * 50)
            print(f"Service: {info['service']}")
            print(f"Path: {info['path']}")
            print("=" * 50)
            print("\n--- METHODS ---")
            for iface, method in info['methods']:
                print(f"  {iface}.{method}")
            print("\n--- PROPERTIES ---")
            for iface, prop in info['properties']:
                print(f"  {iface}.{prop}")
            print("\n--- SIGNALS ---")
            for iface, signal in info['signals']:
                print(f"  {iface}.{signal}")

        elif args.command == 'watch':
            bus.watch(args.service, args.interface, args.property,
                     args.interval, args.path)

        elif args.command == 'batch':
            # Parse args for signature and parameters
            signature = ''
            batch_args = []
            if args.args:
                signature = args.args[0]
                if len(args.args) > 1:
                    batch_args = args.args[1:]

            bus.batch_call(args.interface, args.method, args.services,
                          signature=signature, args=batch_args)

        elif args.command == 'all':
            print("=== SYSTEM BUS ===")
            system_bus = BusCtl(user=False, verbose=False)
            print(system_bus.list_services(flags=['--no-legend']), end='')
            print("\n=== USER BUS ===")
            user_bus = BusCtl(user=True, verbose=False)
            print(user_bus.list_services(flags=['--no-legend']), end='')

        elif args.command == 'well':
            print("=== SYSTEM BUS (Well-Known) ===")
            system_bus = BusCtl(user=False, verbose=False)
            print(system_bus.list_services(flags=['--acquired', '--no-legend']), end='')
            print("\n=== USER BUS (Well-Known) ===")
            user_bus = BusCtl(user=True, verbose=False)
            print(user_bus.list_services(flags=['--acquired', '--no-legend']), end='')

    except subprocess.CalledProcessError as e:
        print(f"Error: {e.stderr if e.stderr else e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nInterrupted", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
