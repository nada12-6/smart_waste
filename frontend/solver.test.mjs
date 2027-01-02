import test from 'node:test'
import assert from 'node:assert/strict'
import {initial,dist,demand,selected,timeline,methodId} from './src/solver.ts'

test('compatibilité des méthodes enregistrées',()=>{
 assert.deepEqual([0,1,2,'plne','branch_and_bound','programmation_dynamique'].map(methodId),
   ['cw','tabou','rvv','plne','branch_and_bound','programmation_dynamique'])
})

const s={...initial,bins:[{id:15,lat:31.64,lng:-8,fill:70},{id:27,lat:31.68,lng:-8.02,fill:69}]}
test('seuil inclusif et contenance fixe',()=>{
 assert.deepEqual(selected(s).map(b=>b.id),[15])
 assert.equal(demand(s,s.bins[0]),105)
})
test('distances symétriques',()=>{
 assert.equal(dist(s.depot,s.bins[0]),dist(s.bins[0],s.depot))
})
test('animation par identifiants CSV avec dépôt implicite',()=>{
 const t=timeline(s,{routes:[[],[15],[]]})
 assert.equal(t[0][0].end,0)
 assert.equal(t[1][0].to,s.bins[0])
 assert.equal(t[1][1].to,s.depot)
 assert.equal(t[1][1].end,360*dist(s.depot,s.bins[0])+30)
})
