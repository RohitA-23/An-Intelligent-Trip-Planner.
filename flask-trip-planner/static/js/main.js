// Simple chat send
async function sendChat(msg){
  const res = await fetch('/chat', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({message: msg})});
  const j = await res.json();
  return j.reply;
}

// Example: currency conversion UI helper
async function convert(amount, from, to){
  const res = await fetch(`/convert?amount=${amount}&from=${from}&to=${to}`);
  return await res.json();
}
