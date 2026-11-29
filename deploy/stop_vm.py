#!/usr/bin/env python3
"""Azure VM self-deallocation, with managed identity and an explicit UTC cutoff."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='/etc/coldchain-cutoff.json')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text())
    vm = config['vm_resource_id']
    if not re.fullmatch(r'/subscriptions/[a-fA-F0-9-]+/resourceGroups/[^/]+/providers/Microsoft.Compute/virtualMachines/[^/]+', vm):
        raise ValueError('Expected a single Azure VM resource ID')
    cutoff = datetime.fromisoformat(config['cutoff_utc'].replace('Z', '+00:00'))
    if cutoff.utcoffset() is None:
        raise ValueError('Cutoff must include a timezone')
    if not args.dry_run and datetime.now(timezone.utc) < cutoff:
        raise RuntimeError('Refusing to deallocate before the configured cutoff')
    # Use AzureCloud's activeDirectoryResourceId for a Resource Manager token.
    query = urllib.parse.urlencode({'api-version': '2018-02-01', 'resource': 'https://management.core.windows.net/'})
    req = urllib.request.Request('http://169.254.169.254/metadata/identity/oauth2/token?' + query, headers={'Metadata': 'true'})
    metadata = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with metadata.open(req, timeout=30) as response:
        token = json.load(response)['access_token']
    headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}
    base = 'https://management.azure.com' + vm
    req = urllib.request.Request(base + '?api-version=2024-07-01', headers=headers)
    with urllib.request.urlopen(req, timeout=60) as response:
        info = json.load(response)
    if args.dry_run:
        print(json.dumps({'result': 'PASS', 'mode': 'dry-run', 'vm': info['name'], 'cutoff_utc': config['cutoff_utc'], 'deallocation_requested': False}))
        return
    req = urllib.request.Request(base + '/deallocate?api-version=2024-07-01', data=b'{}', headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=60) as response:
        if response.status not in (200, 202, 204):
            raise RuntimeError('Unexpected deallocation response')
    print('Azure accepted VM deallocation; compute stops once deallocation completes.', flush=True)


if __name__ == '__main__':
    main()
