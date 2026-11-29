"""Run the rest of MAIN250, then RECENT16 only if MAIN250 finished. Offline launcher; each GM run is a CLI process."""
import json

import claude_experiment as ce

main = ce.run_main_batch()
print(json.dumps({'main250': main}), flush=True)
if main.get('finished'):
    print(json.dumps({'recent16': ce.run_prefix_batch('CLAUDE_V1_RECENT_')}), flush=True)
else:
    print(json.dumps({'recent16': 'not started because MAIN250 stopped early'}), flush=True)
