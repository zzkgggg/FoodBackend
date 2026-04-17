import glob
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
    package_dirs = [out_dir, out_dir / "goodmeal", out_dir / "goodmeal" / "v1"]

    # 确保生成目录与包目录都存在，避免首次生成时写 __init__.py 失败。
    for p in package_dirs:
        p.mkdir(parents=True, exist_ok=True)

    # 确保是包结构，便于 from app.pb... 导入
    for p in package_dirs:
        (p / "__init__.py").write_text("", encoding="utf-8")

    proto_files = glob.glob(str(proto_dir / "goodmeal" / "v1" / "*.proto"))
    if not proto_files:
        print("No proto files found.")
        return 1

    args = [
        "protoc",
        f"-I{proto_dir}",
        # 直接从 grpc_tools 安装目录定位内置 proto，避免依赖 pkg_resources。
        f"-I{Path(protoc.__file__).resolve().parent / '_proto'}",
        f"--python_out={out_dir}",
        f"--pyi_out={out_dir}",
        f"--grpc_python_out={out_dir}",
    ] + proto_files

    print("Running protoc:", " ".join(args))
    code = protoc.main(args)
    if code != 0:
        print("protoc failed with code", code)
        return code

    # 生成代码默认使用 from goodmeal.v1 import ...，这里统一改成仓库内真实包路径。
    for py_file in (out_dir / "goodmeal" / "v1").glob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        content = content.replace("from goodmeal.v1 import ", "from app.pb.goodmeal.v1 import ")
        py_file.write_text(content, encoding="utf-8")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
