import {execFileSync} from 'node:child_process';
import {homedir} from 'node:os';
const home=homedir();
const result=JSON.parse(execFileSync(home+'/.pyenv/versions/3.13.1/bin/python3',['-B',home+'/projects/TazUO/tools/uo_checkpoint.py'],{encoding:'utf8',timeout:15000}));
const minute=new Date().getMinutes();
const wake=result.reports.some(q=>q.alerts.length) || minute%30<5 || (!result.reports.length && (result.running || minute%15<5));
console.log(JSON.stringify(result));
console.log('CINDY_PRECHECK_OK');
process.exit(wake?0:2);
