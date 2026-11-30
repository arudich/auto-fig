// The local host owns the project directory. The browser supplies only the artifact.
export async function saveExport(data){
  const response=await fetch('/api/exports',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const receipt=await response.json().catch(()=>({}));
  if(!response.ok)throw Error(receipt.error||'Could not save the project export.');
  return receipt.error?'Saved to '+receipt.path+' · import pending: '+receipt.error:'Saved to '+receipt.path;
}
