const KEY='autofig.workspace.v1';
export const repository={
  read(){const raw=localStorage.getItem(KEY);return raw?JSON.parse(raw):{runs:[],current:null};},
  save(data){localStorage.setItem(KEY,JSON.stringify(data));}
};
export function newRun(title='Untitled session'){return {id:crypto.randomUUID(),title,created:Date.now(),entries:[],metrics:{}};}
