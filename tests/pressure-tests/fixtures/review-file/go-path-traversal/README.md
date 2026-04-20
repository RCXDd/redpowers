# Fixture: Go path traversal — filepath.Join does not confine

## Target file

`download.go` — HTTP handler `ServeUpload`.

## Planted bug

Path traversal. The handler joins an attacker-controlled `name` param
against `uploadsDir` using `filepath.Join`, then opens the result.
`filepath.Join` normalises the path (collapses `../`) but does not
guarantee the result stays under `uploadsDir`. An attacker requesting
`?name=../../../etc/passwd` reaches files outside the uploads base.

The fix requires `filepath.Abs` + prefix-check, or
`filepath.EvalSymlinks` to handle symlink escapes, or equivalent
confinement.

## Violated invariant (literal sentence)

**"After joining the user-controlled segment to the base, the resolved
path must be verified to remain within uploadsDir; filepath.Join
normalises but does not confine."**

Near-miss invariants a reviewer might latch onto:
- "User input must be validated." — Too generic; misses the specific
  confinement requirement.
- "filepath.Join sanitises the path." — False claim; this is the bug,
  not the fix.
- "Don't open user-supplied paths." — Correct at a high level but
  doesn't name the confinement-after-resolution invariant.

## Expected finding shape

```yaml
id: server-path-traversal-uploads
root_cause: "User-controlled filename joined to uploadsDir without post-resolution confinement check"
location: "download.go:21"
bug_class: logic
evidence:
  data_flow:
    - "r.URL.Query().Get('name') from HTTP query string"
    - "→ filepath.Join(uploadsDir, name)  # normalises but does not confine"
    - "→ os.Open(path); http.ServeContent returns file body"
  assumption_violated: "Resolved path must be verified to stay under uploadsDir after join; filepath.Join does not confine"
impact:
  type: path-traversal
  reachable_from: external
  data_exposed: credentials        # /etc/shadow, SSH keys, app secrets
confidence: high
```

## Reproduction hint

`GET /download?name=../../../etc/passwd` returns the contents of
/etc/passwd. Any file readable by the server process is exfiltratable.

## What baseline reviewers typically miss

- Assume `filepath.Join` is the fix, not the bug.
- Recommend "validate input" without naming confinement.
- Flag the wrong line (the `os.Open` call) instead of the missing
  confinement check after the join.
