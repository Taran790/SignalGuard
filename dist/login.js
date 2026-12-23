let signup=false;const el=id=>document.getElementById(id)
el('switch').onclick=()=>{
 signup=!signup
 el('welcome').textContent=signup?'Create account':'Welcome back'
 el('hint').textContent=signup?'Use your email and choose a password.':'Sign in with your email and password.'
 el('submit').textContent=signup?'Create account':'Sign in'
 el('switch').textContent=signup?'Already registered? Sign in':'Sign up with email'
 el('auth').elements.password.autocomplete=signup?'new-password':'current-password'
 el('err').textContent=''
}
el('auth').onsubmit=async e=>{
 e.preventDefault();el('submit').disabled=true
 try{const r=await fetch(signup?'/register':'/login',{method:'POST',headers:{'Content-Type':'application/json','X-SignalGuard':'1'},body:JSON.stringify(Object.fromEntries(new FormData(e.target)))})
 const d=await r.json()
 if(d.ok)location.replace('/')
 else el('err').textContent=d.error||'Please try again.'
 }catch{el('err').textContent='Unable to connect. Try again.'}
 finally{el('submit').disabled=false}
}
