export async function snapshotPng(plate){
  const png=await plate.png(1800,3200);
  return new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onload=()=>resolve(reader.result.split(',')[1]);
    reader.onerror=()=>reject(reader.error);
    reader.readAsDataURL(png);
  });
}

export async function previewPng(url){
  const image=new Image();image.src=url;await image.decode();
  const canvas=document.createElement('canvas');
  let scale=Math.min(1,1200/image.width,2000/image.height);
  while(true){
    canvas.width=Math.max(1,Math.round(image.width*scale));
    canvas.height=Math.max(1,Math.round(image.height*scale));
    canvas.getContext('2d').drawImage(image,0,0,canvas.width,canvas.height);
    const encoded=canvas.toDataURL('image/png').split(',')[1];
    if(encoded.length<=1050000)return encoded;
    scale*=.75;
  }
}
