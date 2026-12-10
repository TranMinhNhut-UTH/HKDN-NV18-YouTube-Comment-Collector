"""Re-export an existing collection without API access."""
import argparse
import json
import sys
from .__main__ import inside
from .export import export

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='Xuất lại dữ liệu đã lưu, không gọi API')
    parser.add_argument('source')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    source, target = inside(args.source), inside(args.output)
    def read(name):
        return json.loads((source / f'{name}.json').read_text(encoding='utf-8'))
    manifest = read('manifest')
    manifest['reexported_from'] = str(source)
    export(target, read('raw'), read('filtered'), read('statistics'), manifest)
    print(f'Đã xuất lại: {target}')

if __name__ == '__main__':
    main()
