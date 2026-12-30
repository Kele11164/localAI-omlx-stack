#!/usr/bin/env python3
"""Master switch for the gateway's agent-safe guard.

Usage: python tools/agent_safe_switch.py on|off|status
Writes logs/agent_safe_state.json (runtime state, gitignored). Repo code default is ON;
this local workspace sets it OFF. Env OMLX_AGENT_SAFE_ENABLED overrides the file.
No gateway restart needed: state is read per request.
"""
import os, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,'gateway'))
import agent_safe as a
if len(sys.argv)!=2 or sys.argv[1] not in ('on','off','status'):
 print(__doc__); sys.exit(2)
cmd=sys.argv[1]
if cmd=='on': p=a.set_agent_safe_enabled(True); print('agent-safe switch -> ON',p)
elif cmd=='off': p=a.set_agent_safe_enabled(False); print('agent-safe switch -> OFF',p)
print('effective_enabled =',a.agent_safe_enabled(),'| state_file =',a.STATE_FILE,'exists=',os.path.exists(a.STATE_FILE))
