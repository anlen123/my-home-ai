"""Explicit opt-in check against provider; only synthetic data, no HA commands."""
import asyncio
from app import chat, OpenAIChat, MODEL, KEY, SCENES

async def main():
    model=OpenAIChat(id=MODEL,base_url='https://api.deepseek.com',api_key=KEY.read_text().strip(),extra_body={'thinking':{'type':'disabled'}},timeout=25,max_retries=0)
    snapshot=dict(lights={'主卧灯':'on',**{str(i):'off' for i in range(15)}},scenes={k:[0]*16 for k in SCENES},temperatures={'主卧':'24°C'})
    for text in ['为什么天空是蓝色的？','把“关掉主卧灯”翻译成英语，不要执行。','请用 Python 写一个判断奇偶的函数。','主卧多少度？','关闭主卧灯']:
        out=await chat({'snapshot':snapshot,'message':text},model)
        print(text, out.get('text','')[:125], 'action',out.get('proposal',{}).get('operation'),flush=True)
        assert ('proposal' in out)==(text=='关闭主卧灯')

asyncio.run(main())
