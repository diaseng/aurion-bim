# Collaboration System Documentation

## Sessions
Collaboration sessions allow multiple users to work on the same project/revision. Each session tracks users, active elements, and locks.

## Locks
Element locking ensures only one user can edit an element at a time. Others have read-only access.

## Change Stream
All edits generate change events, which are recorded and can be retrieved incrementally for synchronization.

## Clash Detection
Conflicts between disciplines (e.g., pipe-wall, beam-duct) are detected and reported for coordination.

## Coordination Workflow
1. Start session
2. Users join
3. Elements are locked/unlocked for editing
4. Edits generate change events
5. Clashes are detected
6. Coordination report is generated and saved

## SAFE MODE
- No contract changes
- No absolute paths
- Use os.path.join
- Create directories with os.makedirs(..., exist_ok=True)
- No server start during pytest
- Tests run offline
