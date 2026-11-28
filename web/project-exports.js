// The local host owns the project directory. The browser supplies only the artifact.
export async function saveExport(data){
  const response=await fetch('/api/exports',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const receipt=await response.json().catch(()=>({}));
  if(!response.ok)throw Error(receipt.error||'Could not save the project export.');
  return receipt.error?'Saved to '+receipt.path+' · import pending: '+receipt.error:'Saved to '+receipt.path;
}

export async function saveFigure(plate,title,kind){
  if(kind==='svg')return saveExport({kind,title,svg:await plate.exportSvg().text()});
  const blob=await plate.png();
  const data=await new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onload=()=>resolve(reader.result);reader.onerror=()=>reject(reader.error);
    reader.readAsDataURL(blob);
  });
  return saveExport({kind,title,base64:data.split(',')[1]});
}
