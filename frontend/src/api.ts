export async function api<T=any>(path:string, init?:RequestInit):Promise<T>{
  const response=await fetch(path,init);
  if(!response.ok){
    let message="No se pudo completar la consulta ("+response.status+").";
    try { const body=await response.json(); if(typeof body.detail==="string") message=body.detail; } catch {}
    throw new Error(message);
  }
  return response.json();
}
export function queryString(filters:Record<string,string>){
  return new URLSearchParams(Object.entries(filters).filter(([,v])=>v!=="")).toString();
}

