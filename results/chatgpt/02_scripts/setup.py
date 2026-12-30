from pathlib import Path
import shutil,os,sys
root=Path(__file__).resolve().parent
src=Path.cwd()
exclude={'results','claude-convo.txt','part2.txt','.git','.venv','__pycache__','copied.ok'}
def ignore(path,entries):
    return [e for e in entries if e.lower() in exclude or (Path(path)/e).is_symlink() or (Path(path)/e).is_junction()]
assert not root.is_relative_to(src)
print(shutil.disk_usage(root))
for name in ['ORIGINAL','REMOVED','REPAIRED']:
    d=root/name
    if (d/'copied.ok').exists():continue
    shutil.copytree(src if name=='ORIGINAL' else root/'ORIGINAL',d,ignore=ignore,dirs_exist_ok=True,copy_function=shutil.copyfile)
    (d/'copied.ok').touch()
    print(name, sum(1 for f in d.rglob('*') if f.is_file()))

