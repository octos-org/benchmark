# Under Harbor egress control, compose services without explicit networking join the sidecar network
# namespace, so the Frontier-CS judge loses its own address and the name "judge" stops resolving. Give the
# judge explicit networking (the compose default network) so it stays a separate host, as in public mode.
import glob, os, sys
n = 0
for ds in sys.argv[1:]:
    for p in sorted(glob.glob(os.path.join(ds, "*", "environment", "docker-compose.yaml"))):
        s = open(p).read()
        if s.count("\n  judge:\n") != 1:
            raise SystemExit(f"{p}: no single judge service")
        if "networks:" in s:
            continue
        open(p, "w").write(s.replace("\n  judge:\n", "\n  judge:\n    networks:\n    - default\n"))
        n += 1
print(n, "compose files patched")
