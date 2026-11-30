// Carry failed requests forward on their branch. A successful child already supplies its edit text.
export function revisionContext(data, path, currentRequest) {
  const text = [];
  for (let i=0; i<path.length; i++) {
    const r=path[i], child=path[i+1], seen=new Set();
    text.push(r.text);
    const critique=data.automatedChain?.stages.find(s=>s.id===r.id)?.critique;
    if (critique) text.push('Automated critic: '+critique.observation+' '+critique.instruction);
    const events=data.feedback.filter(f=>f.revision===r.id);
    const boundary=child ? events.findIndex(f=>f.id===child.id) : -1;
    for (const f of boundary<0 ? events : events.slice(0,boundary)) {
      if (!['comment','request'].includes(f.kind) || f.id===currentRequest) continue;
      if (f.kind==='request' && data.revisions.some(v=>v.id===f.id)) continue;
      if (seen.has(f.value)) continue;
      seen.add(f.value);
      text.push((f.kind==='request'?'Earlier revision request: ':'Reader comment: ')+f.value);
    }
  }
  const last = path[path.length-1];
  const priorLayout = [...(data.machineEvents||[])].reverse().find(event=>{
    if(event.kind!=='machine-draw-end')return false;
    const result=JSON.parse(event.value);
    return (result.layoutContext||result.detail.includes('Label layout:'))&&
      (event.revision===last?.id||result.request===last?.id);
  });
  if (priorLayout) {
    const {detail,layoutContext}=JSON.parse(priorLayout.value);
    if(detail.includes('Label layout:'))text.push('Previous local layout check: '+detail.slice(detail.indexOf('Label layout:')));
    if(layoutContext)text.push(layoutContext);
  }
  return text;
}
