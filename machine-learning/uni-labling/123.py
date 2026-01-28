import pandas as pd

MAXLEN=512
FILEPATH = './raw/angry_train.txt'
df = pd.read_csv(FILEPATH, sep='\t')
list_A=[]
for text in df['review']:
    if len(text) > MAXLEN:
        list_A.append(text)
print(len(list_A))