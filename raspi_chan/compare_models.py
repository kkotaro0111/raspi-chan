"""Run the same two sample prompts on each installed model, without saving results."""
import sys
import time
from raspi_chan.mind import infer, valid

for model in sys.argv[1:] or ['0.5', '1.5']:
    history = []
    for request in ['午後、頭はほんのり暖かい。好きな音を想像し、日記に短い一文を書いて。敬語、質問は禁止。',
                    '午後、頭はぽかぽか。小さな発見を想像し、日記に短い一文を書いて。敬語、質問は禁止。']:
        t = time.monotonic()
        text = infer(request,model,90)
        print(model,round(time.monotonic()-t,1),valid(text,history,16),repr(text),flush=True)
        history.append(text)
