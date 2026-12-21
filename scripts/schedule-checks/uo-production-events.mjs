import {execFileSync} from 'node:child_process';
import {homedir} from 'node:os';
const home=homedir();
const events=JSON.parse(execFileSync(home+'/.pyenv/versions/3.13.1/bin/python3',['-B',home+'/projects/TazUO/tools/uo_patrol_events.py','--claim'],{encoding:'utf8',timeout:10000}));
if (!Array.isArray(events)) throw new Error('bad patrol response');
console.log('CINDY_PRECHECK_OK');
process.exitCode=events.length ? 0 : 2;
