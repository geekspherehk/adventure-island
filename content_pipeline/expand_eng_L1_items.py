#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""擴充 english.json L1（Fun at school）試煉題庫：保留現有 15 題，追加 20 題課本衍生題。
題目全部基於 Longman English Leap 3A Unit 1 內容（見 英文單元一掌握單元素材補充.md）：
  詞彙(11項活動) / Can you play...? / play the+樂器 vs play+球棋 / and·but·or /
  Mr Walker 閱讀 / all 自然拼讀 / Exercise A 對話理解。
最終 L1 題庫：A 9→16、B 4→12、C 2→7，共 35 題（8 題/場 隨機抽，多變化）。
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "app", "static", "data", "english.json")

kb = json.load(open(DATA, encoding="utf-8"))
lv = kb["levels"][0]
node = lv if "items" in lv else lv["level"]
items = node["items"]

NEW_A = [
    {"id":"eng-L1-A10","q":"『打羽毛球』用英語怎麼説？",
     "options":["play badminton","play basketball","play the badminton","play a badminton"],
     "answer":"play badminton","explain":"羽毛球 = badminton，屬球類，前面不加 the。",
     "hint":"badminton 是球類。","distractorType":"surface","bloom":"remember","zpd":1,"kpId":"kp-play-the"},
    {"id":"eng-L1-A11","q":"『彈鋼琴』用英語怎麼説？",
     "options":["play piano","play the piano","play a piano","play pianos"],
     "answer":"play the piano","explain":"鋼琴是樂器，前面要加 the。",
     "hint":"樂器有 the。","distractorType":"surface","bloom":"remember","zpd":1,"kpId":"kp-play-the"},
    {"id":"eng-L1-A12","q":"下列哪項是樂器（musical instrument）？",
     "options":["football","basketball","recorder","Chinese chess"],
     "answer":"recorder","explain":"recorder 是直笛（樂器）；football/basketball 是球類，Chinese chess 是棋類。",
     "hint":"樂器會發出音樂。","distractorType":"surface","bloom":"remember","zpd":1,"kpId":"kp-vocab-activities"},
    {"id":"eng-L1-A13","q":"— Can you play football? — ______________",
     "options":["Yes, I can.","No, I don't.","Yes, I do.","I like football."],
     "answer":"Yes, I can.","explain":"Can you...? 用 Yes, I can. / No, I can't. 回答。",
     "hint":"找含有 can 的回答。","distractorType":"procedural","bloom":"understand","zpd":1,"kpId":"kp-can-ability"},
    {"id":"eng-L1-A14","q":"『吹風笛』用英語怎麼説？（課文 Mr Walker 會的樂器）",
     "options":["play bagpipes","play the bagpipes","play a bagpipe","play bagpipe"],
     "answer":"play the bagpipes","explain":"bagpipes（風笛）是樂器，前面加 the；文中 Mr Walker 會 play the bagpipes。",
     "hint":"樂器有 the。","distractorType":"surface","bloom":"remember","zpd":1,"kpId":"kp-play-the"},
    {"id":"eng-L1-A15","q":"下列哪個單詞與 wall 押韻（都有 all 音）？",
     "options":["call","cat","pen","dog"],
     "answer":"call","explain":"wall 和 call 都以 all 結尾，發 /ɔːl/。",
     "hint":"看結尾字母組合。","distractorType":"surface","bloom":"remember","zpd":1,"kpId":"kp-phonics-all"},
    {"id":"eng-L1-A16","q":"『踢足球』用英語怎麼説？",
     "options":["play football","play the football","play a football","play footballs"],
     "answer":"play football","explain":"football 是球類，前面不加 the。",
     "hint":"球類無 the。","distractorType":"surface","bloom":"remember","zpd":1,"kpId":"kp-play-the"},
]

NEW_B = [
    {"id":"eng-L1-B5","q":"我想表達「我喜歡運動和音樂」，應該怎麼説？",
     "options":["I like sports but music.","I like sports and music.","I don't like sports or music.","I like sports, I like music."],
     "answer":"I like sports and music.","explain":"and 連接兩個都喜歡的事物。",
     "hint":"『和』對應 and。","distractorType":"conceptual","bloom":"understand","zpd":2,"kpId":"kp-connectives"},
    {"id":"eng-L1-B6","q":"我想表達「我不喜歡運動，也不喜歡音樂」，應該用哪個連詞？",
     "options":["and","but","or","so"],
     "answer":"or","explain":"否定句中連接兩個都不喜歡的項目用 or：I don't like sports or music.",
     "hint":"否定句裏並列用 or。","distractorType":"conceptual","bloom":"understand","zpd":2,"kpId":"kp-connectives"},
    {"id":"eng-L1-B7","q":"下面哪一句用了錯誤的 the？",
     "options":["He can play the guitar.","She can play the piano.","I can play the basketball.","They can play the violin."],
     "answer":"I can play the basketball.","explain":"basketball 是球類，前面不加 the；樂器（guitar/piano/violin）前才加 the。",
     "hint":"球類不需要 the。","distractorType":"conceptual","bloom":"apply","zpd":2,"kpId":"kp-play-the"},
    {"id":"eng-L1-B8","q":"According to the text, can Mr Walker play the bagpipes?",
     "options":["Yes, he can.","No, he can't.","Only on Monday.","The text doesn't say."],
     "answer":"Yes, he can.","explain":"文中說 Mr Walker 會 play the bagpipes。",
     "hint":"找 bagpipes 那句。","distractorType":"near-miss","bloom":"understand","zpd":2,"kpId":"kp-reading-net"},
    {"id":"eng-L1-B9","q":"Phonics 填空：We mustn't play football in the ______.（mall / wall / fall）",
     "options":["mall","wall","fall","tall"],
     "answer":"mall","explain":"mall 商場；句子意思：我們不能在商場裏踢足球。",
     "hint":"商場是玩耍的地方但不是運動場。","distractorType":"conceptual","bloom":"apply","zpd":2,"kpId":"kp-phonics-all"},
    {"id":"eng-L1-B10","q":"根據課本 Exercise A 的對話：女孩會拉小提琴，她在星期幾有小提琴課？",
     "options":["Monday","Tuesday","Wednesday","Thursday"],
     "answer":"Monday","explain":"對話中 Girl 説：I have violin lessons on Monday.",
     "hint":"找 violin lessons 後的星期。","distractorType":"near-miss","bloom":"understand","zpd":2,"kpId":"kp-reading-net"},
    {"id":"eng-L1-B11","q":"根據課本 Exercise A 的對話：男孩不喜歡音樂，但他喜歡______。",
     "options":["swimming","table tennis","violin","basketball"],
     "answer":"swimming","explain":"對話中 Boy 説：I don't like music, but I like swimming.",
     "hint":"but 後面接他喜歡的運動。","distractorType":"near-miss","bloom":"understand","zpd":2,"kpId":"kp-connectives"},
    {"id":"eng-L1-B12","q":"根據課本 Exercise A 的對話：兩人最後決定一起報哪個課後班？",
     "options":["violin class","swimming class","table tennis class","basketball class"],
     "answer":"table tennis class","explain":"男孩和女孩都喜歡 table tennis，所以説 Let's join the table tennis class together.",
     "hint":"找兩人都喜歡的活動。","distractorType":"procedural","bloom":"apply","zpd":2,"kpId":"kp-connectives"},
]

NEW_C = [
    {"id":"eng-L1-C3","q":"According to the text, which TWO sports can Mr Walker NOT play?",
     "options":["football and rugby","table tennis and badminton","the bagpipes and violin","basketball and swimming"],
     "answer":"table tennis and badminton","explain":"文中 Mr Walker 説：I can't play table tennis or badminton.",
     "hint":"找 No, I can't 後的兩項。","distractorType":"near-miss","bloom":"analyze","zpd":3,"kpId":"kp-reading-net"},
    {"id":"eng-L1-C4","q":"下列哪一句正確使用了 but？",
     "options":["I like sports and I don't like music.","I like sports but I don't like music.","I like sports or I don't like music.","I don't like sports but music."],
     "answer":"I like sports but I don't like music.","explain":"but 表示轉折，連接『喜歡』與『不喜歡』。",
     "hint":"『但』對應 but，且前後意思相反。","distractorType":"conceptual","bloom":"analyze","zpd":3,"kpId":"kp-connectives"},
    {"id":"eng-L1-C5","q":"Phonics：下列哪個單詞『不』含 all 的發音 /ɔːl/？",
     "options":["call","fall","small","cat"],
     "answer":"cat","explain":"call/fall/small 都含 all 音；cat 發 /kæt/，不含。",
     "hint":"cat 結尾是 at，不是 all。","distractorType":"surface","bloom":"analyze","zpd":3,"kpId":"kp-phonics-all"},
    {"id":"eng-L1-C6","q":"根據課本 Exercise A 的對話：男孩一開始説他喜歡______和______。",
     "options":["sports and music","swimming and music","sports and table tennis","violin and basketball"],
     "answer":"sports and music","explain":"對話開頭 Boy 説：I like sports and music.",
     "hint":"開頭第一句。","distractorType":"near-miss","bloom":"understand","zpd":3,"kpId":"kp-connectives"},
    {"id":"eng-L1-C7","q":"Reading: Mr Walker can play football, rugby ______ the bagpipes.",
     "options":["and","but","or","so"],
     "answer":"and","explain":"三者都是他會的，肯定句并列用 and。",
     "hint":"他三項都會，是并列肯定。","distractorType":"conceptual","bloom":"apply","zpd":3,"kpId":"kp-reading-net"},
]

items["A"].extend(NEW_A)
items["B"].extend(NEW_B)
items["C"].extend(NEW_C)

json.dump(kb, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("L1 items after expand:",
      "A", len(items["A"]), "B", len(items["B"]), "C", len(items["C"]),
      "= total", len(items["A"])+len(items["B"])+len(items["C"]))
