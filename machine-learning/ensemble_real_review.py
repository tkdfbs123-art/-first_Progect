# 각 좋은 퍼포먼스모델을 섞어서만듬
import os
import random
import numpy as np
import pandas as pd
import tensorflow as tf
from soynlp.normalizer import repeat_normalize
from transformers import AutoTokenizer, TFDistilBertModel

# 실행할 때마다 결과가 똑같이 나오도록 해쉬값을 고정합니다.
def reset_seeds(seed=42):
    os.environ['PYTHONHASHSEED'] = str(seed)
    tf.random.set_seed(seed)
    np.random.seed(seed)
    random.seed(seed)

reset_seeds() # 함수 실행

MAX_LEN = 128
MODEL_NAME = "monologg/distilkobert"
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, trust_remote_code=True)

PATH = "./real_reviews/"
# 감정별 모델 가중치 파일 경로
EMOTION_FILES = {
    '희(Happy)':   f'{PATH}happy_model.h5',
    '노(Angry)':   f'{PATH}angry_model.h5',
    '애(Sad)':     f'{PATH}sad_model.h5',
    '애(Love)':    f'{PATH}love_model.h5',
    '락(Fun)':     f'{PATH}fun_model.h5',
    '불만(Complaint)': f'{PATH}complaint_model.h5'
}

class DistilBertLayer(tf.keras.layers.Layer):
    def __init__(self, model_name, **kwargs):
        super().__init__(**kwargs)
        self.bert = TFDistilBertModel.from_pretrained(model_name, from_pt=True)

    def call(self, inputs):
        input_ids = inputs[0]
        attention_mask = inputs[1]
        outputs = self.bert(input_ids, attention_mask=attention_mask)
        return outputs[0]

def clean_text(text):
    if not isinstance(text, str): return ""
    return repeat_normalize(text, num_repeats=2)

def build_model():
    input_ids = tf.keras.layers.Input(shape=(MAX_LEN,), dtype=tf.int32, name="input_ids")
    attention_mask = tf.keras.layers.Input(shape=(MAX_LEN,), dtype=tf.int32, name="attention_mask")

    bert_layer = DistilBertLayer(MODEL_NAME)
    last_hidden_state = bert_layer([input_ids, attention_mask])
    cls_token = last_hidden_state[:, 0, :]

    x = tf.keras.layers.Dropout(0.2)(cls_token)

    # 이름을 강제로 지정해줍니다 (저장된 파일과 맞추기 위함)
    output = tf.keras.layers.Dense(1, activation='sigmoid', name='dense')(x)

    model = tf.keras.models.Model(inputs=[input_ids, attention_mask], outputs=output)
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
    return model

# 2. 모든 모델 로드 함수
def load_all_emotion_models(emotion_files):
    loaded_models = {}
    print(f"[시스템] 총 {len(emotion_files)}개의 감정 모델을 로드합니다...")

    for emotion_name, file_path in emotion_files.items():
        if not os.path.exists(file_path):
            print(f"  [경고] 파일이 없습니다: {file_path}")
            continue

        try:
            # 메모리 청소! 이걸 해야 이름이 dense_1, dense_2로 안 바뀝니다.
            tf.keras.backend.clear_session()

            model = build_model()
            model.load_weights(file_path, by_name=True)
            loaded_models[emotion_name] = model
            print(f"  - 로드 성공: {emotion_name}")

        except Exception as e:
            print(f"  [치명적 오류] {emotion_name} 모델 로드 실패: {e}")

    if not loaded_models:
        print("\n[비상] 로드된 모델이 하나도 없습니다!")
        exit()

    return loaded_models

my_models = load_all_emotion_models(EMOTION_FILES)

# 3. 통합 예측 함수
def predict_multi_emotion(text, models, tokenizer):
    cleaned_text = clean_text(text)
    encodings = tokenizer(cleaned_text, truncation=True, padding='max_length', max_length=MAX_LEN, return_token_type_ids=False, return_tensors='tf')
    inputs = {'input_ids': encodings['input_ids'], 'attention_mask': encodings['attention_mask']}

    # 퍼센트 조절
    BIAS_SCORES = {
        '희(Happy)': 0.10,
        '노(Angry)': 0.0,
        '애(Sad)': 0.0,
        '애(Love)': -0.10,
        '락(Fun)': 0.0,
        '불만(Complaint)': -0.10
    }

    scores = {}
    # print(f"\n[상세 점수표] 문장: {text[:20]}...")
    for emotion_name, model in models.items():
        try:
            pred = model(inputs, training=False)
            raw_prob = float(pred[0][0])

            bias = BIAS_SCORES.get(emotion_name, 0.0)
            final_prob = max(0.0, min(1.0, raw_prob + bias))

            scores[emotion_name] = round(final_prob, 4)
            # bar = "■" * int(final_prob * 10)
            # print(f"  - {emotion_name}: {final_prob:.4f} (원점수: {raw_prob:.4f}) {bar}")

        except Exception as e:
            scores[emotion_name] = 0.0

    if not scores: return "에러", 0.0, {}
    best_emotion = max(scores, key=scores.get)
    best_score = scores[best_emotion]
    return best_emotion, best_score, scores

# [테스트 실행 및 CSV 저장]
print("\n[다중 감정 분석 테스트]")
test_sentences = [
    "엄청 친절하시고 치킨도 너무 부드러운데 양도 많아요 ㅠ생맥은 시원하구 넘 ,, 완벽한 맛집 💛💛💛💛💛진짜 넘 맛있어여.,,❤️❤️",
    "저 이렇게 맛있는 치킨 처음 먹어봐요…😭 호바트랑 간장 순살 반반 시켰는데 둘다레전드존맛 양념이 엄청 잘 버무러져있는데 치킨이 바삭해여…👼🏻 호바트는 꼭 드세요ㅠ 시중의 청양마요들이랑 뭔가 다른 맛이 나는데 그게 넘넘 마싰어요💗",
    "순살로 반반 두 마리 시켰어요. 순살, 간장, 양념, 갈릭 시켰는데 산더미로 나왔네요. ",
    "주인이 손님 가려서 대응, 돈 많이 안쓰면 인사도 안함. 친절한척 손님 가려서 대응하는거 어휴...",
    "음식 맛있긴 한데 일단 내부가 너무 더러워요 전에 올 때도 많이 느꼈는데 갈수록 더 더러워지네요 종이컵에 고춧가루 묻어있고 물통에도 고춧가루 붙어있고 밥 그릇에도 붙어있고;;",
    "그리고 제가 여기 맛을 아는데 일반 시켰더니 안경 쓴 알바생이 살짝 째려보더니 매운맛으로 바꿔서 주네요 ㅋㅋ 그래놓고 매운맛으로 바꿨냐니까 띠꺼운 표정으로 '아니요' 한마디 하고 마는데 서비스가 너무 별로여서 다시는 안 올거 같아요~ 무슨 양아치들이 알바하는줄 알았네",
    "오늘 기분 나쁜 일이 있어서 남깁니다.처음 매장 안에 들어왔을때 4인테이블에 2명씩 앉아있는 2팀의 손님이 있었습니다.그래서 저희도 2명이지만 많은 손님이 없어서 4인테이블에 앉았어요. 그랬더니 2인테이블로 가라고 하시더라고요? 앞으로 손님 더 많아질꺼같으니 그런가보다~ 했는데 식사 하고 있는데 저희 뒤로 온 손님들도 2명인데 4인 테이블에 앉아도 아무 말도 안하시더라고요매장안에 있는 모든 손님이 다 2명씩 왔는데 저희한테만 그러시니 기분이 나쁘더라고요?모~두 공평하게 안내해주세요~ ㅋㅋ",
    "저는 매운 음식을 정말 좋아하고, 제 주변에는 매운 음식을 저만큼 잘 먹는 사람이 없습니다. 신길동 짬뽕 2번 완뽕 경험 있습니다. 그렇게 맵부심 뿜뿜한 상태로, 10여 년간 꿈에서만 보았던 디진다 돈까스를 먹으러 왔어요. 코를 찌르는, 처음 맡아보는 매운 냄새에 겁을 먹었다가 첫 입을 먹은 순간 너무 뜨거워서 입천장이 바로 벗겨졌어요 ..😂 튀김옷 분리 이슈만 아니면 다 좋았을텐데 그것 말고는 뭐, 고기 잡내도 없고, 바삭하고, 생각보다 기분 좋게 매운맛이라 좋았습니다. 공복에 겔포스 하나 먹고 먹은건데도 속이 신기하게 괜찮아요. 개인적으로 '돈까스' 는 제가 굳이 돈 주고 사 먹는 음식은 아닙니다만 디진다 소스 때문에 여기가 또 생각날 것 같습니다. 배불러서 남겼는데, 포장이 불가한 점은 너무 아쉬워요.",
    "오늘 시험 개빡세서 너무 힘들었는데, 음식먹으니까 속이 뻥 뚫려서 좋았어요",
    "너무 힘든일이 있었는데, 서비스가 제 마음을 녹였어요",
    "진짜 스트레스 받았는데, 배달이 늦어서 더 빡쳐요",
    "의외로 신라면리조또 존맛입니다 ㅋㅋ 단체모임하면서 재밌게 먹다 가용!!❤️👍❤️",
    "광주에서 전주로 오랜만에 친구를 보러갔다가 찾은 전북대술집 분위기는 이자카야인데 아늑하니 분위기가 술마시기 좋았습니다. 안주로 먹었던 치킨난바도 맛있었는데 특이 셀러드가 이쁘게 잘 나와서 보기도 좋았어요. 야키토리도 숯불향 가득이라 존맛! 전주맛집 ㅇㅈ 사이드로 신라면리조또까지 먹었는데, 너무 배부르고 즐거운 시간을 보냈습니다~!!! 다음에도 또 놀러올꺼 같아요~! 🙂🙃🙂",
    "단체모임하기 좋아요",
    "친구들하고 오랜만에 역전 가서 기분 좋았었는데, 알바분 서비스러 마음이 팍 식었네유 살얼음 파인애플 먼저 나와서 숟가락 4개 주시는 과정에서 바쁜건 알지만 바쁘다고 숟가락 탁 3개 테이블에 던지고 가면서 기분이 확 상하더라구요^^… 술이랑 안주는 역시 역전이라 맛있었지만 바쁘다고 숟가락은 던지고 가시는 일은 없었으면 좋겠습니다 🥲",
    "친규들이랑 재밌게 먹다왔어요"
]

THRESHOLD = 0.6
results_list = []

for text in test_sentences:
    predicted_label, confidence, all_scores = predict_multi_emotion(text, my_models, tokenizer)
    final_label = predicted_label
    if confidence < THRESHOLD:
        final_label = "무감정/모름"

    print(f"문장: {text[:30]}...")
    print(f"👉 결과: {final_label} ({confidence*100:.2f}%)")
    print("-" * 50)

    row_data = {'리뷰내용': text, '최종예측': final_label, '확신도': f"{confidence:.2f}", '1순위감정': predicted_label}
    row_data.update(all_scores)
    results_list.append(row_data)

df = pd.DataFrame(results_list)
file_name = "./EMOTION_RESULT/emotion_analysis_result.csv"

if not os.path.exists("./EMOTION_RESULT"):
    os.makedirs("./EMOTION_RESULT")

if os.path.exists(file_name):
    df.to_csv(file_name, mode='a', index=False, header=False, encoding='utf-8-sig')
    print(f"\n✅ 기존 파일에 추가됨: {file_name}")
else:
    df.to_csv(file_name, mode='w', index=False, header=True, encoding='utf-8-sig')
    print(f"\n✅ 새 파일 생성됨: {file_name}")