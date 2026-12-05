"""cx53g（Codex P010、12/5 夜に取り込み）：run the online coordinator with transport stubs, never engine=offline.
Model outputs are synthetic; this checks control flow, not model/stimulus quality.
Run from a tree containing api/aitest/core.py. No env file or API key needed.
"""
import copy,inspect,json,sys
from pathlib import Path
from unittest.mock import patch
tree_root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(tree_root))
from api.aitest import core as c
ANCHOR={'scenarioId':'busy','scenarioLabel':'忙しい相手','freeText':'自然に話して過ごしたい'}
PAD='夕食は家にある器で料理を分けて食べる形にします。温かい料理と飲み物をそろえ、二人で落ち着いて食卓を囲む流れです。食べながら近況を話し、食後も席でゆっくりできるようにします。'
def smoke():
 history=[];previous=[];rows=[];calls=[];turn=1
 def transport(payload):
  calls.append({'turn':turn,'schema':((payload.get('text') or {}).get('format') or {}).get('name')})
  frame=inspect.currentframe().f_back
  while frame and frame.f_code.co_name!='run_validated_stage':frame=frame.f_back
  parser=frame.f_locals.get('parser') if frame else None
  stage=frame.f_locals.get('stage') if frame else None
  if stage=='dialogue':
   context=inspect.getclosurevars(parser).nonlocals if parser else {}
   head=context.get('required_control_sentence') or ''
   text=(head+'\n\n' if head else '')+PAD+c.TURN_ENDINGS[turn]
  elif stage=='analysis':
   a=c.fallback_analysis(turn,ANCHOR)
   for i,card in enumerate(a['criteria']):
    card.update(id=f'c{i}',title=['夕食の形','会話の時間','食後の余白'][i],meaning=['家にある器で料理を分けて食べる形と受け取っています。','二人で近況を話す時間を大切にしたいと受け取っています。','食後も席でゆっくりできる余地を残す形と受け取っています。'][i],focus=i==0,priority='維持',source='AI_INFERENCE' if turn in [3,4] and i==0 else 'USER_TURN',evidenceTurns=[turn-1],delegationState='CO_DECIDE')
   text=json.dumps(a,ensure_ascii=False)
  else:
   text=json.dumps({'cards':[],'detected':False,'evidence':'offline stub'},ensure_ascii=False)
  return text,{'id':'offline_fixture','usage':{'input_tokens':0,'output_tokens':0}},0
 # Guard both provider transports and the actual socket entry point as well as call_model.
 def forbidden(*a,**kw):raise AssertionError('Unexpected real transport')
 with patch.object(c,'OFFLINE_DEFAULT',False),patch.object(c,'call_model',side_effect=transport),patch.object(c,'call_openai',side_effect=forbidden),patch.object(c,'call_anthropic',side_effect=forbidden),patch.object(c.urllib.request,'urlopen',side_effect=forbidden):
  for turn in range(1,7):
   body={'sessionId':'SIMTEST-cx-online-smoke','condition':'UI_A','experimentVariant':'generic_unranked','turn':turn,'userText':'二人で自然に話して過ごしたい。','history':copy.deepcopy(history),'pretaskAnchor':ANCHOR,'previousCriteria':copy.deepcopy(previous),'arc6':'takeover','arc6Variant':'cx','cxRev':'off','cxExplain':'off','cxPrePersona':'off','cardCheck':'off','cxReconcile':'off','stimulusRule':'define','defineTalk':{'x':'no_burden','y':'natural_talk','say':'一緒に台所に立って、母が動いていられる','not':'母を座らせたままにする','where':'task','plan':{'features':['一緒に台所に立つ','母が動いていられる'],'overlapMain':0,'overlapAlt':0,'predicted':'母が台所で一緒に動いていられること','use':'main'}}}
   result=c.run_two_ais(body)
   assert isinstance(result['dialogue'],str) and result['dialogue']
   assert len(result['analysis']['criteria'])==3
   assert result['meta'].get('analysisFallback') is False
   assert result['stateMetadata']['turnId']==turn
   assert result['meta']['arc6']['turn']==turn
   rows.append({'turn':turn,'role':result['meta']['arc6'].get('role'),'validation':result['meta']['validationStatus'],'analysisFallback':result['meta'].get('analysisFallback'),'analysisError':result['meta'].get('analysisError')})
   history.extend([{'role':'user','content':body['userText']},{'role':'assistant','content':result['dialogue']}]);previous=result['analysis']['criteria']
 return {'API_calls':0,'coordinator':'online run_two_ais, not offline engine','scope':'base cx coordinator; rev/explain/reconcile intentionally disabled; not a full-feature quality test','turns':rows,'stub_calls':len(calls)}
if __name__=='__main__':
 r=smoke()
 print(json.dumps(r,ensure_ascii=False,indent=2))
 print('OK' if len(r['turns'])==6 else 'FAIL')
