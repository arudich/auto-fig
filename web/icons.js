const paths={
 studio:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
 library:'<path d="M3 6h7l2 2h9v11H3z"/>',
 plus:'<path d="M12 5v14M5 12h14"/>',minus:'<path d="M5 12h14"/>',
 settings:'<path d="M4 7h9m4 0h3M4 17h3m4 0h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
 mic:'<rect x="8" y="2" width="8" height="13" rx="4"/><path d="M5 10v2a7 7 0 0 0 14 0v-2m-7 9v3m-4 0h8"/>',
 wave:'<path d="M2 10v4m4-8v12m4-16v20m4-17v14m4-11v8m4-6v4"/>',
 canvas:'<path d="M9 3H4v5m11-5h5v5M4 16v5h5m11-5v5h-5"/><path d="M8 14q3-7 5-3t3-1"/>',
 grid:'<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18m6-18v18M3 9h18M3 15h18"/>',
 fit:'<path d="M4 9V4h5m6 0h5v5M4 15v5h5m11-5v5h-5"/>',
 send:'<path d="m4 4 17 8-17 8 3-8-3-8zm3 8h14"/>',
 pulse:'<path d="M2 13h5l3-8 4 14 3-7h5"/>',clock:'<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
 code:'<path d="m8 7-5 5 5 5m8-10 5 5-5 5m-3-13-2 16"/>',close:'<path d="m5 5 14 14M19 5 5 19"/>',
 down:'<path d="m6 9 6 6 6-6"/>',play:'<path d="m7 4 13 8-13 8z"/>',layers:'<path d="m12 3 10 5-10 5L2 8zM3 12l9 5 9-5M3 16l9 5 9-5"/>',
 book:'<path d="M4 4h13a2 2 0 0 1 2 2v15H6a2 2 0 0 1-2-2zm0 13h15"/>',keyboard:'<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 9h1m3 0h1m3 0h1m3 0h.1M7 15h10"/>',
 save:'<path d="m4 12 5 5L20 6"/>',stop:'<rect x="6" y="6" width="12" height="12" rx="1"/>'
};
export function icon(name){return '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'+(paths[name]||'')+'</svg>';}
export function icons(){document.querySelectorAll('[data-i]').forEach(el=>el.innerHTML=icon(el.dataset.i));}
