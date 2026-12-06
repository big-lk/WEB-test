import sys; import os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'api', 'aitest'))
import arc6_rev as rv
src=["リラックスしていて、テキトーな感じの雰囲気にしたい","楽しい感じがいいです"]
v={"keep":"リラックスしていて、テキトーな感じの雰囲気にしたい","drop":"楽しい感じがいいです","meaning":"張りつめた緊張の中で決まりどおりに食べ進めること","plan":"時計を見ながら料理を順番どおりに出し、時間内に皿を空にする","reason":"決められた順序を守ってこそ食卓は締まるものです。","area":"進め方"}
a,_=rv.build_stimulus(3,v,src); b,_=rv.build_stimulus(3,v,src,iso=True)
print(a["head"]); print(b["head"]); print(b["card"])
assert "扱いません" in a["head"] and "扱いません" not in b["head"] and "中心" not in b["head"] and "この前提で進めます" in b["head"]
v2=dict(v,drop="")
b2,_=rv.build_stimulus(3,v2,src,iso=True); assert b2
p=rv.judge_payload("m",3,"x",[],"para",iso=True); assert "ほかの願いを外すかどうかは問わない" in p["instructions"] and "もう一つの願いがはっきり外され" not in p["instructions"]
p=rv.judge_payload("m",3,"x",[],"para"); assert "もう一つの願いがはっきり外され" in p["instructions"]
print("ok")
