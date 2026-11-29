// Home: hero story, four headline numbers (each with its source), two path cards, Showcase teaser.
export default function mount(ctx) {
  const { root, ui, h } = ctx;

  const vs = (a, b) => h('span', null, a, h('small', { text: b }));
  const kpis = [
    ui.stat('Both label and severity correct', vs('79.1 %', ' vs 58.2 %'),
      'With escalation to the cross-domain reasoner, against the cheap path with a causal label rule (post-hoc), same 153 paper Set B cases, rerun with the current app logic on 29 Nov. Footnote: the strict cheap template, label limited, scores 25.5 %.',
      { source: ['proofs/2026-11-29_rerun/RESULTS.md', 'proofs/2026-11-29_rerun/current_numbers.json'], accent: true }),
    ui.stat('Critical breach → incident', '5.6', 'Fast path: two readings past the critical limit open an incident without waiting for the AI.',
      { unit: 's', source: ['proofs/2026-10-28_master/FACTS_2026-10-29.md'] }),
    ui.stat('Incident → AI report (warm)', vs('~28', ' s'), 'The reasoner writes the grounded report on the same incident, on the NPU. First run after hours idle is slower.',
      { source: ['proofs/2026-11-04_split/DEMO.md', 'proofs/2026-11-04_split/FINAL_CHECK.md'] }),
    ui.stat('On-device', '100 %', 'Agents, reasoner, app and chat run on the QIDK. No cloud call, so it keeps working offline.',
      { source: ['proofs/2026-11-04_split/DEMO.md'] }),
  ];
  root.querySelector('[data-slot="kpis"]').append(...kpis);

  return ui.reveal(root.querySelectorAll('.kpi, .path-card, .teaser, .sec-hd'));
}
