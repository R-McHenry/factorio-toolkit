"""Writes request filters the way the language takes them: python asks.py iron-plate=40 copper-cable=60"""
import sys
print("[" + ", ".join(f'{{index: {i}, name: {a.split("=")[0]}, quality: normal, comparator: "=", count: {a.split("=")[1]}}}'
                       for i, a in enumerate(sys.argv[1:], 1)) + "]")
