const el = (name, text) => {
  const node = document.createElement(name);
  if (text !== undefined) node.textContent = text;
  return node;
};
function evidence(label, path) {
  const link = el('a', label);
  link.href = '/api/feedback/evidence?path=' + encodeURIComponent(path);
  return link;
}
const at = id => document.getElementById(id);
let last = '';
function show(data) {
  const open = new Set([...document.querySelectorAll('details[open]')].map(node => node.id));
  const studies = new Map(data.interventions.map(row => [row.id, row]));
  at('units').textContent = data.units;
  at('status').textContent = data.reviews + ' review units with classified change requests · ' +
    data.pending.length + ' awaiting classification · Refreshes every 15 seconds';
  const repeats=at('repeats');repeats.replaceChildren(el('h2','Repeated Complaints'));
  for(const flag of data.repeatFlags){
    const row=el('details');row.id='repeat-'+flag.theme;row.open=open.has(row.id)||location.hash==='#'+row.id;
    const state=flag.unverified.length?'Needs follow-up':flag.possible.length?'Possible recurrence':'Checked against recorded evidence';
    row.append(el('summary',flag.label+' · '+state),el('p',flag.observations+' distinct observations across '+flag.units+' review units · '+flag.repeatedEntries+' repeated entries on the same revision.'));
    if(flag.possible.length)row.append(el('p','Awaiting classification · '+flag.possible.join(', ')));
    if(flag.unverified.length)row.append(el('p','Sources awaiting a linked check · '+flag.unverified.join(', ')));
    const theme=data.themes.find(t=>t.id===flag.theme);
    if(theme){
      const seen=new Set();
      for(const item of theme.evidence.slice().reverse()){
        const key=item.review+' '+item.quote;
        if(seen.has(key))continue;
        seen.add(key);
        const line=el('p',item.topic+' · “'+item.quote+'”');
        if(item.review.includes('/')){
          const [room,id]=item.review.split('/');
          const link=el('a','Open revision');
          link.href='/review.html?'+new URLSearchParams({room,v:id});
          line.append(' ',link);
        }
        row.append(line);
      }
      for(const study of theme.interventions.map(id=>studies.get(id)).filter(s=>s.reviewedSources?.length)){
        row.append(el('p',study.result),evidence('Inspect the recorded check',study.sources[0]));
      }
    }
    repeats.append(row);
  }
  const cards = data.themes.map(theme => {
    const card = el('details');
    card.id = theme.id;
    card.open = open.has(card.id) || (!last && theme.priority.length > 0);
    const title = el('summary', theme.label);
    const counts = el('span', theme.reviews + ' review units · ' + theme.mentions +
      ' mentions · repeated within ' + theme.repeatedWithin + ' units');
    counts.className = 'metrics';
    title.append(counts);
    card.append(title);
    if (theme.priority.length) card.append(el('p', 'The reader explicitly prioritized this difficulty.'));
    card.append(el('h3', 'What Changed and What We Know'));
    if (!theme.interventions.length) card.append(el('p', 'No linked outcome study yet.'));
    for (const id of theme.interventions) {
      const trial = studies.get(id);
      const section = el('div'); section.className = 'study';
      section.append(el('strong', trial.layer + ' · ' + trial.change), el('p', trial.signal),
        el('p', trial.sample + ' ' + trial.result), el('p', trial.decision));
      for (const t of trial.trials || []) {
        const details = el('details');
        details.id = theme.id + '-' + trial.id + '-' + t.case + '-' + t.arm;
        details.open = open.has(details.id);
        details.append(el('summary', t.title + ' · ' + t.arm + ' · ' +
          (t.complete ? 'complete' : t.image ? 'partial figure' : 'no figure')));
        details.append(el('p',t.finding));
        const checks = el('ul');
        for (const [name, result] of t.checks) checks.append(el('li', name + ' — ' + result));
        details.append(checks, el('p', 'First panel ' + (t.firstMs == null ? 'unavailable' : (t.firstMs / 1000).toFixed(1) + ' s') +
          ' · Elapsed ' + (t.elapsedMs / 1000).toFixed(1) + ' s · Tokens ' + (t.tokens ?? 'unreported')));
        if (t.image) details.append(evidence('Open actual PNG', t.image), document.createTextNode(' · '));
        details.append(evidence('Run record', t.record));
        section.append(details);
      }
      const refs = el('small', 'Sources ');
      for (const path of trial.sources) refs.append(evidence(path.split('/').slice(-2).join('/'),path),document.createTextNode('  '));
      section.append(refs);
      card.append(section);
    }
    const citations = el('details'); citations.id = theme.id + '-evidence'; citations.open = open.has(citations.id);
    citations.append(el('summary', 'Read the original observations'));
    const list = el('ul'); list.className = 'quotes';
    for (const note of theme.evidence) {
      const row = el('li', '“' + note.quote + '” ');
      row.append(el('small', note.topic + ' · ' + note.source)); list.append(row);
    }
    citations.append(list); card.append(citations);
    return card;
  });
  at('themes').replaceChildren(...cards);
  at('pending').replaceChildren();
  if (data.pending.length) {
    at('pending').append(el('h2', 'Awaiting Classification'));
    for (const item of data.pending) {
      const row = el('details'); row.id = 'pending-' + item.source; row.open = open.has(row.id);
      row.append(el('summary', item.topic), el('p', item.quote),
        el('small', 'Suggested themes · ' + (item.suggested.join(', ') || 'unassigned')));
      at('pending').append(row);
    }
  }
}
async function refresh() {
  try {
    const response = await fetch('/api/feedback', {cache:'no-store'});
    if (!response.ok) throw Error('Could not load the review history.');
    const data = await response.json();
    const next = JSON.stringify(data);
    if (next !== last) show(data);
    last = next;
  } catch (err) {
    last = '';
    at('status').textContent = err.message + ' Retrying shortly.';
  } finally {
    setTimeout(refresh, 15000);
  }
}
refresh();

at('coverage').addEventListener('toggle', async () => {
  if (!at('coverage').open) return;
  try {
    const response = await fetch('/api/feedback/coverage', {cache:'no-store'});
    if (!response.ok) throw Error('Coverage unavailable.');
    const bank = await response.json();
    at('coverage-counts').textContent = Object.entries(bank.counts).map(([stage, total]) =>
      stage + ' · ' + (bank.exactCovered[stage] || 0) + '/' + total + ' attempted · ' +
      (bank.completedCovered[stage] || 0) + ' with a completed PNG'
    ).join('   |   ') + '. Exact prompt matches in saved live runs. Slide acceptance is graded separately.' +
      (bank.unreadable.length ? ' Some records could not be read.' : '');
  } catch (error) { at('coverage-counts').textContent = error.message; }
});

at('preferences').addEventListener('toggle', async () => {
  if (!at('preferences').open) return;
  try {
    const response = await fetch('/api/feedback/preferences', {cache:'no-store'});
    if (!response.ok) throw Error('Preference evidence unavailable.');
    const evidence = await response.json();
    at('preference-counts').textContent = evidence.uniqueImagePairs + ' distinct image pairs. ' +
      Object.entries(evidence.counts).map(([result, count]) => count + ' ' + result).join(' · ') +
      '. Only votes cast after the predictions were sealed can count as agreement.';
  } catch (error) { at('preference-counts').textContent = error.message; }
});
