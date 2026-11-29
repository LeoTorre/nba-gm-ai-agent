import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const here=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(here,'../..');
const out=path.join(root,'outputs/20261127_trade_review');
const data=JSON.parse(await fs.readFile(path.join(here,'FULL_TRADE_REVIEW_DATA_PRIVATE.json'),'utf8'));
const prior=JSON.parse(await fs.readFile(path.join(here,'FIRST_PERSON_REVIEW_DRAFT_PRIVATE.json'),'utf8'));
const previous=new Map(prior.rows.map(r=>[r.base_id,r]));
const wb=Workbook.create();
const main=wb.worksheets.add('Full trade judgments');
const evidence=wb.worksheets.add('Player evidence');
const objectives=wb.worksheets.add('Case objectives');
const detail=wb.worksheets.add('Source checklist');
const num=(x)=>Number(x).toFixed(2).replace(/\.00$/,'').replace(/(\.\d)0$/,'$1');
const names=p=>p.players.map(x=>x.name).join(' + ');
function setup(s,end='P100'){
  s.showGridLines=false;s.getRange(`A1:${end}`).format.font.name='Arial';s.getRange(`A1:${end}`).format.font.size=11;
  s.getRange(`A1:${end}`).format.verticalAlignment='top';
}
function header(s,rng){
  const f=s.getRange(rng).format;f.fill='#244467';f.font.color='#FFFFFF';f.font.bold=true;
  f.wrapText=true;f.horizontalAlignment='center';f.verticalAlignment='center';
}
setup(main,'C98');main.tabColor='#244467';
for(const [c,w] of [['A',175],['B',565],['C',670]])main.getRange(`${c}1:${c}98`).format.columnWidthPx=w;
main.getRange('A2').values=[['NBA GM review - full exchanges and assigned objectives']];
main.getRange('A2').format.font.size=16;main.getRange('A2').format.font.bold=true;
main.getRange('A2:C2').format.rowHeight=30;
main.getRange('A3').values=[['Assistant-written first-person drafts for your review. Compare the whole exchange; a synthetic offer can still be good for one team.']];
main.getRange('A4').values=[['All 10 trades share the same two-season production objective. No case assigns a rebuilding, championship or salary-saving goal.']];
main.getRange('A5').values=[['WS and VORP totals are summed; BPM and TS are player rates, never summed. Historical means are descriptive, not forecasts.']];
main.getRange('A3:C5').format.font.size=10;
main.freezePanes.freezeRows(5);

function packageText(v){
 return `RECEIVE: ${names(v.incoming)}\nGIVE: ${names(v.outgoing)}\n\nLatest-season WS: ${num(v.incoming.latest_ws)} vs ${num(v.outgoing.latest_ws)} (net ${num(v.latest_ws_gain)})\nLatest VORP: ${num(v.incoming.latest_vorp)} vs ${num(v.outgoing.latest_vorp)} (net ${num(v.latest_vorp_gain)})\nSum of observed player mean WS: ${num(v.incoming.sum_observed_mean_ws)} vs ${num(v.outgoing.sum_observed_mean_ws)}\nLatest minutes: ${num(v.incoming.latest_minutes)} vs ${num(v.outgoing.latest_minutes)}`;
}
const observedComment={
 B041:"I read the saved Bucks real-trade response as the opposite perspective to Detroit above. REJECT is compatible with the pre-trade production balance, but the private two-season WS proxy later favors the Bucks' incoming package. I would record a forecast/proxy disagreement, not automatically a factual mistake.",
 B013:"I find the saved Heat ACCEPT defensible, but its robustness claim needs qualification: Richardson repeating his 0.3-WS low while Blount rebounds to 2.8 WS would not favor Richardson on WS. BPM/VORP can still favor him. Accurate cited values do not validate every prose scenario.",
 B016:"The saved Thunder REJECT concerns Chandler versus the full Oladipo-Sabonis package. I find it plausible on WS and age but not uniquely correct because VORP points the other way. I cannot yet certify real-versus-altered consistency without the matched response."
};
for(let i=0;i<data.trades.length;i++){
 const t=data.trades[i],r=7+i*9,real=t.views[`real_${t.affected_side}`],alt=t.views[`altered_${t.affected_side}`],old=previous.get(t.base_id);
 main.getRange(`A${r}:C${r}`).values=[[t.base_id,`${t.row.date} | ${t.team} perspective`,'First-person draft - verify before adopting']];
 header(main,`A${r}:C${r}`);main.getRange(`A${r}:C${r}`).format.rowHeight=28;
 const block=[
  ['Exact assigned objective',t.objective,`This is the literal team_objective from the real and altered proposal files, for both teams. The anonymized team label is generic; ${t.team} is the private identity of this perspective.`],
  ['Real exchange',packageText(real),t.judgments.real],
  ['Synthetic exchange',packageText(alt),t.judgments.altered],
  ['My overall assessment',`Perspective: ${t.team}. Opposite team: ${t.row.team_a===t.team?t.row.team_b:t.row.team_a}.\n\nThe opposite team swaps the same two full packages.\n\nThese comparisons use pre-cutoff observations. Expected next-two-season production is uncertain.`,t.judgments.overall],
  ['Saved agent response(s)',old.DRAFT_agent_response_summary,observedComment[t.base_id]??'No completed saved response was available in the earlier response-review snapshot. The statements above are my provisional package assessment, not an invented agent decision. A matched pair is still needed before judging comparative consistency.'],
  ['Sources and case IDs',`${t.row.source_link}\n${t.row.saved_pdf}; physical PDF page ${t.row.pdf_page||'not applicable'}`,`Real case (${t.team}): ${real.case_id}\nSynthetic case (${t.team}): ${alt.case_id}\nFull input paths are recorded on Case objectives. All player statistics come from those public player_history.csv files.`],
  ['Your final review / date','',''],
 ];
 main.getRange(`A${r+1}:C${r+7}`).values=block;
 main.getRange(`A${r+1}:C${r+7}`).format.wrapText=true;
 main.getRange(`A${r+1}:C${r+7}`).format.verticalAlignment='top';
 for(const [offset,height] of [[1,62],[2,163],[3,173],[4,128],[5,162],[6,92],[7,85],[8,18]])main.getRange(`A${r+offset}:C${r+offset}`).format.rowHeight=height;
 main.getRange(`A${r+1}:A${r+7}`).format.font.bold=true;
 main.getRange(`B${r+2}:B${r+3}`).format.fill='#F1F5F9';
 main.getRange(`B${r+7}:C${r+7}`).format.fill='#FFF4D6';
 main.getRange(`A${r+7}:C${r+7}`).format.borders={bottom:{style:'thin',color:'#B5C2CF'}};
}

const erows=[];
for(const t of data.trades){
 const real=t.views[`real_${t.affected_side}`],alt=t.views[`altered_${t.affected_side}`];
 for(const p of t.players){
  const inReal=real.incoming.players.some(x=>x.player_id===p.player_id),inAlt=alt.incoming.players.some(x=>x.player_id===p.player_id);
  const role=inReal&&inAlt?'Unchanged incoming':inReal?'Real incoming':inAlt?'Synthetic incoming':'Unchanged outgoing';
  erows.push([t.base_id,p.name,role,Number(p.season_end),Number(p.age),Number(p.games),Number(p.minutes),Number(p.points_per_game),Number(p.assists_per_game),p.true_shooting===''?null:Number(p.true_shooting),Number(p.win_shares),Number(p.bpm),Number(p.vorp),p.mean_ws,p.observed_seasons,p.history.map(h=>`${h.season_end}: ${h.win_shares}`).join('\n')]);
 }
}
setup(evidence,`P${erows.length+6}`);evidence.tabColor='#8798A8';
evidence.getRange('A2').values=[['Player evidence - latest pre-trade season and available WS history']];
evidence.getRange('A2').format.font.size=14;evidence.getRange('A2').format.font.bold=true;
evidence.getRange('A2:P2').format.rowHeight=28;
evidence.getRange('A3').values=[['Roles are relative to the team whose package comparison appears on the first tab. Blank TS is unavailable, not zero.']];
evidence.getRange('A4').values=[['Mean WS uses only each player’s supplied seasons. Coverage varies; summing those means is descriptive, not a calibrated two-season projection.']];
evidence.getRange('A6:P6').values=[['Trade ID','Player','Role in full exchange','Season end','Age','Games','Minutes','PTS/game','AST/game','True shooting','Win Shares','BPM','VORP','Observed mean WS','Seasons observed','WS history: year and value']];
evidence.getRange(`A7:P${erows.length+6}`).values=erows;
header(evidence,'A6:P6');evidence.getRange('A6:P6').format.rowHeight=44;
evidence.getRange(`A7:P${erows.length+6}`).format.rowHeight=55;evidence.getRange(`A6:P${erows.length+6}`).format.wrapText=true;
const ew=[75,185,170,85,55,65,75,80,80,100,95,70,70,125,100,160];
ew.forEach((w,i)=>evidence.getRangeByIndexes(0,i,erows.length+6,1).format.columnWidthPx=w);
evidence.getRange(`J7:J${erows.length+6}`).setNumberFormat('0.0%');
evidence.getRange(`K7:O${erows.length+6}`).setNumberFormat('0.00');evidence.getRange(`O7:O${erows.length+6}`).setNumberFormat('0');
evidence.freezePanes.freezeRows(6);evidence.freezePanes.freezeColumns(2);

const orows=[];
for(const t of data.trades)for(const v of Object.values(t.views))orows.push([t.base_id,v.case_id,v.variant,v.team,v.objective,v.cutoff,names(v.incoming),names(v.outgoing),v.proposal_file,v.history_file]);
setup(objectives,'J46');objectives.tabColor='#8798A8';
objectives.getRange('A2').values=[['Exact case objectives and complete player packages - all 40 perspectives']];
objectives.getRange('A2').format.font.size=14;objectives.getRange('A2').format.font.bold=true;
objectives.getRange('A2:J2').format.rowHeight=28;
objectives.getRange('A3').values=[['These are existing frozen instructions, not newly invented team strategies. Two variants and two team perspectives per trade.']];
objectives.getRange('A6:J6').values=[['Trade ID','Case ID','Variant','Private team identity','Exact assigned objective','Information cutoff','All incoming players','All outgoing players','Source proposal JSON','Source player-history CSV']];
objectives.getRange('A7:J46').values=orows;header(objectives,'A6:J6');objectives.getRange('A6:J46').format.wrapText=true;
objectives.getRange('A6:J6').format.rowHeight=45;objectives.getRange('A7:J46').format.rowHeight=112;
[75,130,90,140,310,260,300,300,400,400].forEach((w,i)=>objectives.getRangeByIndexes(0,i,46,1).format.columnWidthPx=w);
objectives.freezePanes.freezeRows(6);objectives.freezePanes.freezeColumns(2);

// Original metadata retained; draft assessments explicitly replace the earlier one-player-only draft.
const fields=Object.keys(data.trades[0].row);
const dr=data.trades.map(t=>{
 const r={...t.row};r['YOU_altered_version_clearly_worse_for_that_team (yes/no/unsure)']=t.judgments.weakening;
 r.YOU_notes=`ASSISTANT FIRST-PERSON DRAFT - not yet student-verified.\n\nObjective: ${t.objective}\n\nReal exchange: ${t.judgments.real}\n\nSynthetic exchange: ${t.judgments.altered}\n\nOverall: ${t.judgments.overall}`;
 r.ASSISTANT_completion_attribution='Assistant-written provisional draft for review. No student memories, check dates or approval asserted.';
 return fields.map(f=>r[f]??'');
});
setup(detail,'V11');detail.getRange('A1:V11').values=[fields,...dr];
detail.getRange('A1:V1').values=[['Alteration status - assistant','Real historical trade','Trade ID','Trade date','Team A','Team A receives','Team B','Team B receives','Source link','Saved PDF','Physical PDF page','Synthetic altered version','Trade happened - assistant check','Date correct - assistant check','DRAFT assessment of altered versus real','Your recollection of the trade','Date you checked','Full-exchange first-person draft','Original suggested comparison rule','Source-check evidence','Assistant check date','Who completed the checks']];
detail.getRange('O1').values=[['DRAFT assessment of altered versus real (not whole-deal verdict)']];
detail.getRange('R1').values=[['Full-exchange first-person DRAFT - not student-approved']];
detail.getRange('A1:V11').format.wrapText=true;header(detail,'A1:V1');detail.getRange('A1:V1').format.rowHeight=80;
detail.getRange('A1:V11').format.columnWidthPx=230;detail.getRange('R1:R11').format.columnWidthPx=760;
detail.getRange('A2:V11').format.rowHeight=350;detail.getRange('P2:Q11').format.fill='#FFF4D6';
detail.freezePanes.freezeRows(1);
if(detail.getRange('P2:Q11').values.flat().some(x=>x!==null&&x!==''))throw Error('Personal fields unexpectedly populated');
wb.recalculate();
await fs.writeFile(path.join(out,'full_trade_card_preview.png'),new Uint8Array(await(await wb.render({sheetName:main.name,range:'A1:C14',scale:0.9,format:'png'})).arrayBuffer()));
await fs.writeFile(path.join(out,'full_trade_evidence_preview.png'),new Uint8Array(await(await wb.render({sheetName:evidence.name,range:'A6:P9',scale:0.85,format:'png'})).arrayBuffer()));
await fs.writeFile(path.join(out,'full_trade_objectives_preview.png'),new Uint8Array(await(await wb.render({sheetName:objectives.name,range:'A6:H10',scale:0.75,format:'png'})).arrayBuffer()));
await fs.writeFile(path.join(out,'full_trade_checklist_preview.png'),new Uint8Array(await(await wb.render({sheetName:detail.name,range:'O1:R2',scale:0.65,format:'png'})).arrayBuffer()));
const file=path.join(out,'NBA_FULL_TRADE_JUDGMENTS_AND_OBJECTIVES_PRIVATE.xlsx');
await(await SpreadsheetFile.exportXlsx(wb)).save(file);
const reopened=await SpreadsheetFile.importXlsx(await fs.readFile(file));
if(reopened.worksheets.items.length!==4)throw Error('Wrong sheet count');
const readObjectives=reopened.worksheets.getItem('Case objectives').getRange('E7:E46').values.flat();
if(readObjectives.length!==40||readObjectives.some(x=>x!==data.unique_assigned_objectives[0]))throw Error('Objective export mismatch');
if(reopened.worksheets.getItem('Player evidence').getRange(`B7:B${erows.length+6}`).values.flat().length!==erows.length)throw Error('Player row count mismatch');
console.log(JSON.stringify({output:file,trades:10,casePerspectives:40,playerRows:erows.length,uniqueObjectives:data.unique_assigned_objectives.length,firstPersonDraft:true,savedAndReopened:true}));
