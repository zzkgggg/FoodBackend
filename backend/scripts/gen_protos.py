import glob
import os
import sys
from pathlib import Path


def main() -> int:
    try:
        from grpc_tools import protoc
    except Exception as e:
        print("grpc_tools not installed:", e)
        return 1

    repo_root = Path(__file__).resolve().parents[2]
    proto_dir = repo_root / "proto"
    out_dir = repo_root / "backend" / "app" / "pb"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 确保是包结构，便于 from app.pb... 导入
    for p in [out_dir, out_dir / "goodmeal", out_dir / "goodmeal" / "v1"]:
        (p / "__init__.py").write_text("", encoding="utf-8")

    proto_files = glob.glob(str(proto_dir / "goodmeal" / "v1" / "*.proto"))
    if not proto_files:
        print("No proto files found.")
        return 1

    args = [
        "protoc",
        f"-I{proto_dir}",
        f"--python_out={out_dir}",
        f"--pyi_out={out_dir}",
        f"--grpc_python_out={out_dir}",
    ] + proto_files

    print("Running protoc:", " ".join(args))
    code = protoc.main(args)
    if code != 0:
        print("protoc failed with code", code)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
