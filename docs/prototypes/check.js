(async()=>{
 const el=s=>document.querySelector(s), check=(ok,msg)=>{if(!ok)throw Error(msg)}
 check(el('form button[type=submit]'),'Find receivers missing')
 if(!new URL(location.href).searchParams.has('variant')){
   check(document.body.dataset.layout==='C','Frequency first must be the default')
   check(el('form input').id==='frequency','Keyboard order must start with frequency')
 }
 const first="ABC".indexOf(document.body.dataset.layout)
 for(let n=0;n<3;n++){
 const mode=el('#mode')
 mode.value='CW';mode.dispatchEvent(new Event('change',{bubbles:true}))
 const freq=el('#frequency')
 freq.value='14250';freq.dispatchEvent(new Event('input',{bubbles:true}))
 check(mode.value==='CW','Manual mode lost')
 el('form button[type=submit]').click()
 check(el('progress')?.offsetWidth,'Missing progress bar')
 await new Promise(done=>setTimeout(done,2400))
 const radios=document.querySelectorAll('input[name=receiver]')
 check(radios.length===4 && radios[0].checked,'Expected recommendation and three options')
 check(!el('dialog[open]'),'Search opened SDR without confirmation')
 radios[1].click()
 check(!el('dialog[open]'),'Selection opened SDR')
 el('#launch').click()
 check(el('dialog[open]')?.innerText.includes('14.250') && el('dialog').innerText.includes('New Haven'),'Wrong handoff')
 el('dialog').close()
 el('#forward').click()
 check(document.body.dataset.layout==='ABC'[(first+n+1)%3],'Layout did not change')
 check(el('input[name=receiver]:checked').value==='1' && radios[1].checked && el('#frequency').value.includes('14'),'Lost state')
 freq.value='0';freq.dispatchEvent(new Event('input',{bubbles:true}))
 el('form button[type=submit]').click()
 check(!el('#launch').offsetWidth && el('[role=alert]').innerText,'Invalid input left stale results')
 }
 return 'Passed all three layouts'
})()
