import streamlit as st
import random
import json

st.title("席決めアプリ")

# ===== 人数・テーブル =====
n = st.number_input("人数", 1, 100, 6)
table_input = st.text_input("テーブル構成（例: 4,4,2）")
tables = list(map(int, table_input.split(","))) if table_input else []

people = []
talk_skill = {}
grade = {}
gender = {}
drink = {}

# ===== 読み込み処理（ここ超重要：入力より前）=====
if "load_data" in st.session_state:
    try:
        with open("members.json","r",encoding="utf-8") as f:
            members = json.load(f)

        for i,name in enumerate(st.session_state.load_data):
            if i < n:
                st.session_state[f"name{i}"] = name
                st.session_state[f"talk{i}"] = "高い" if members[name]["talk"]==3 else "普通" if members[name]["talk"]==2 else "低い"
                st.session_state[f"grade{i}"] = members[name]["grade"]
                st.session_state[f"gender{i}"] = members[name]["gender"]
                st.session_state[f"drink{i}"] = ["飲まない","弱い","普通","強い"][members[name]["drink"]]

        del st.session_state.load_data

    except:
        st.error("読み込み失敗")

st.write("## 参加者情報")
# ===== 入力 =====
for i in range(n):
    
    name = st.text_input(
    f"名前{i+1}",
    key=f"name{i}",
    value=st.session_state.get(f"name{i}", "")
    )
    people.append(name)

    talk_label = st.radio(f"{name}の会話力", ["高い","普通","低い"], horizontal=True, key=f"talk{i}")
    talk_skill[name] = {"高い":3,"普通":2,"低い":1}[talk_label]

    grade[name] = st.radio(f"{name}の回生",[1,2,3,4],horizontal=True,key=f"grade{i}")
    gender[name] = st.radio(f"{name}の性別",["M","F"],horizontal=True,key=f"gender{i}")

    drink_label = st.radio(f"{name}の飲酒レベル",["強い","普通","弱い","飲まない"],horizontal=True,key=f"drink{i}")
    drink[name] = {"強い":3,"普通":2,"弱い":1,"飲まない":0}[drink_label]
    
# ===== 人間関係 =====
relation = {}

m = st.number_input("関係ペア数",0,100,0)
for i in range(m):
    p1 = st.selectbox("人1",people,key=f"p1{i}")
    p2 = st.selectbox("人2",people,key=f"p2{i}")
    val = st.slider("関係",-5,5,0,key=f"rel{i}")
    relation[(p1,p2)] = val

# ===== メンバー管理 =====
st.write("## メンバー管理")

# 読み込み
try:
    with open("members.json","r",encoding="utf-8") as f:
        members = json.load(f)
except:
    members = {}

# 選択
selected = st.multiselect("メンバー選択", list(members.keys()))

# 読み込みボタン
if st.button("読み込み"):
    st.session_state.load_data = selected
    st.rerun()

# 保存ボタン
if st.button("保存"):
    for name in people:
        if name:
            members[name] = {
                "talk":talk_skill[name],
                "grade":grade[name],
                "gender":gender[name],
                "drink":drink[name]
            }

    with open("members.json","w",encoding="utf-8") as f:
        json.dump(members,f,ensure_ascii=False,indent=2)

    st.success("保存完了")

# 削除
delete_target = st.selectbox("削除するメンバー", [""] + list(members.keys()))

if st.button("削除") and delete_target:
    members.pop(delete_target)

    with open("members.json","w",encoding="utf-8") as f:
        json.dump(members,f,ensure_ascii=False,indent=2)

    st.success("削除完了")
    st.rerun()


# ===== 重み =====
st.write("## 重み調整")
w_relation = st.slider("人間関係",0,5,2)
w_talk = st.slider("会話",0,5,1)
w_grade = st.slider("回生",0,5,1)
w_gender = st.slider("男女",0,5,1)
w_drink = st.slider("飲酒",0,5,1)

# ===== アルゴリズム =====

def random_seating():
    shuffled = people[:]
    random.shuffle(shuffled)

    # 飲まない人を前に
    non = [p for p in shuffled if drink[p]==0]
    others = [p for p in shuffled if drink[p]!=0]

    arranged = non + others

    seating=[]
    idx=0
    for size in tables:
        seating.append(arranged[idx:idx+size])
        idx+=size
    return seating

def total_score(seating):
    score=0

    # 人間関係
    for table in seating:
        for i in range(len(table)):
            for j in range(i+1,len(table)):
                score += w_relation * relation.get((table[i],table[j]),0)

    # 会話
    for table in seating:
        talk_sum = sum(talk_skill[p] for p in table)
        score += w_talk * talk_sum

    # 回生
    for table in seating:
        score += w_grade * len(set(grade[p] for p in table))

    # 男女
    for table in seating:
        m = sum(1 for p in table if gender[p]=="M")
        f = sum(1 for p in table if gender[p]=="F")
        score -= w_gender * abs(m-f)

    # 飲酒（飲まない固める）
    for table in seating:
        non = sum(1 for p in table if drink[p]==0)
        if non >= len(table)//2:
            score += w_drink * 5

    return score

def best_seating():
    best=None
    best_score=-9999

    for _ in range(10000):
        s=random_seating()
        sc=total_score(s)

        if sc>best_score:
            best=s
            best_score=sc

    return best,best_score

# ===== 実行 =====

if st.button("席決定"):
    if not tables or sum(tables)!=n:
        st.error("テーブル構成ミス")
    elif "" in people:
        st.error("名前未入力あり")
    else:
        result,score = best_seating()

        st.write(f"## スコア: {score}")

        for i,table in enumerate(result):
            st.write(f"### テーブル{i+1}")
            st.write(" / ".join(table))