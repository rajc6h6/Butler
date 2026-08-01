#!/usr/bin/env python3
"""Arc C demo: prints env vars to set for simulated price jump.
Usage: python scripts/inject_price_mock.py --item aata --old-price 80 --new-price 115"""
import argparse

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--item", required=True)
    p.add_argument("--old-price", type=float, required=True)
    p.add_argument("--new-price", type=float, required=True)
    args = p.parse_args()
    print(f"\nSet these env vars, then restart the server:")
    print(f"  PRICE_MOCK_ITEM={args.item}")
    print(f"  PRICE_MOCK_OLD_PRICE={args.old_price}")
    print(f"  PRICE_MOCK_NEW_PRICE={args.new_price}")
    print(f"\nThe resolution node will substitute {args.item} unit_price_inr with {args.new_price}")
    print(f"The budget node will surface the delta before payment.")

if __name__ == "__main__":
    main()
