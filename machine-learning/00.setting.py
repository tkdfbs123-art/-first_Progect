# 딥러닝 : 머신러닝의 한 종류
# 인공신경망
# 연산량 / 메모리 요구량
# 각 플렛폼, 프레임워크 딥러닝을 위한 기술
# intel, MS, nivida, amd, apple, open source
# pytorch / tenserflow
# cuda 기술, 라이브러리, 플렛폼 -> nvidia
# nvidia 그래픽카드
# 그래픽카드 드라이버 최신으로 업데이트
# cuda 설치
# cuDNN 설치

# 콘솔
# nvcc -V
# nvidia-smi

# 딥러닝 학습 시스템에 cuda와 tensorflow 환경을 구축하고자 합니다
# 우리 시스템의 하드웨어 사양을 확인
# intel i7-4770/4790 (4세대)
# 주의 intel core 1세대, 2세대(3세대)는 tensorflow-gpu 사용 불가
# cpu에 필요 기능이 없음

# nvidia GTX 960 지원되는 cuda 버전 제한

# windows 10 : tensorflow의 gpu 지원 버전 제약
# 2.3 / 2.10

# 콘다 환경 비활성화
# conda deactivate

# 기존 환경 삭제
# conda env remove -n ateam -y

# conda 환경 생성
# conda create -n ateam python=3.10 -y

# 생성된 tf-gpu 환경에서 아래 명령 실행
# conda activate ateam

# conda-forge 채널 추가
# conda config --add channels conda-forge
# conda config --set channel_priority flexible

# gtx 960 + tf-2.10 환경에서
# cudatoolkit / cudnn 의 호환 버전 : 11.2 / 8.1
# conda install cudatoolkit=11.2 cudnn=8.1 -c conda-forge -y

# Windows native GPU 지원 마지막 버전
# tensorflow 2.10.1
# pip install tensorflow==2.10.1

# TensorFlow 2.10은 NumPy 1.x와 호환됩니다
# conda install pandas matplotlib tqdm lxml -y

# 필요시 numpy 삭제
# conda remove numpy -y

# pip install "numpy>=1.21,<1.24"

# 필요시 six 설치
# conda install six

# 한국어 자연어 처리 (konlpy)
# conda install jpype1 -y
# pip install konlpy

#기타 유용한 라이브러리
# pip install scikit-learn notebook

# GPU 확인
import tensorflow as tf
print(f"TensorFlow Version: {tf.__version__}")
gpus = tf.config.list_physical_devices('GPU')
if gpus:
    print(f"GPU Detected: {len(gpus)} -> {gpus}")
else:
    print("WARNING: GPU not detected.")

# KoNLPy 확인
from konlpy.tag import Okt
okt = Okt()
print(okt.morphs("리눅스 환경에서 딥러닝 설정 완료!"))