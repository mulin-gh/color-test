import streamlit as st
import random
import time
import os

# ==========================================
# 1. 配置与数据层 (Data & Config Layer)
# ==========================================

# 模拟题库数据配置
# 在实际使用中，你需要根据你手头的30张图片实际情况修改这里
# 建议：将文件名、正确答案、干扰项整理好
def load_question_bank():
    """
    加载由用户提供的30道真题数据，并根据答案类型智能生成干扰项
    """
    # 1. 原始数据配置 (来源于用户提供的 Excel)
    # 格式: (图片ID, 正确答案)
    raw_data = [
        (1, "909"), (2, "29"), (3, "69"), (4, "88"), (5, "60"),
        (6, "162"), (7, "916"), (8, "56"), (9, "628"), (10, "602"),
        (11, "268"), (12, "985"), (13, "6289"), (14, "6098"), (15, "2901"),
        (16, "8609"), (17, "熊猫"), (18, "三角形和圆形"), (19, "圆形"), (20, "牛"),
        (21, "蜻蜓"), (22, "鹅"), (23, "金鱼"), (24, "燕子"), (25, "羊"),
        (26, "兔"), (27, "蝴蝶"), (28, "圆圈和剪刀"), (29, "899022"), (30, "621989")
    ]

    # 2. 定义干扰项备选池 (用于非数字题)
    # 我们把用户提供的答案作为基础，再补充一些常见色觉测试物体，增加混淆度
    object_pool = [
        "熊猫", "牛", "羊", "金鱼", "兔", "鹅", "燕子", "蜻蜓", "蝴蝶", 
        "圆形", "三角形和圆形", "圆圈和剪刀",
        "狗", "鸡", "鸭", "松鼠", "茶壶", "杯子", "正方形", "五角星", "眼镜"
    ]

    questions = []

    for img_id, correct_ans in raw_data:
        options = []
        
        # --- 策略分支 A: 数字类题目 ---
        if correct_ans.isdigit():
            # 逻辑：生成7个长度相同的不同数字
            length = len(correct_ans)
            distractors = set()
            
            # 安全计数器，防止死循环
            max_attempts = 0 
            while len(distractors) < 7 and max_attempts < 100:
                max_attempts += 1
                # 生成相同位数的随机数
                if length == 2:
                    val = str(random.randint(10, 99))
                elif length == 3:
                    val = str(random.randint(100, 999))
                elif length == 4:
                    val = str(random.randint(1000, 9999))
                elif length >= 5:
                    # 对于长数字，生成相近的干扰项更有意义
                    val = str(random.randint(10**(length-1), (10**length)-1))
                
                if val != correct_ans:
                    distractors.add(val)
            
            options = list(distractors) + [correct_ans]

        # --- 策略分支 B: 文字/物体类题目 ---
        else:
            # 逻辑：从物体池中随机抽选7个不同的物体
            distractors = set()
            temp_pool = [x for x in object_pool if x != correct_ans] # 排除正确答案
            
            # 如果池子够大，直接抽；不够大就允许少许重复(通常够用)
            if len(temp_pool) >= 7:
                distractors = set(random.sample(temp_pool, 7))
            else:
                # 理论上不会走到这里，但为了代码健壮性
                distractors = set(temp_pool)
            
            options = list(distractors) + [correct_ans]

        # 3. 打乱选项顺序
        random.shuffle(options)

        # 4. 构建题目对象
        # 注意：这里假设图片文件名为 1.jpg, 2.jpg... 且位于 images 文件夹内
        questions.append({
            "id": img_id,
            "image_path": f"images/{img_id}.jpeg",
            "correct": correct_ans,
            "options": options
        })

    return questions

# ==========================================
# 2. 状态管理层 (State Management)
# ==========================================

# 初始化 Session State (Streamlit 的核心，用于在刷新间保持变量)
if 'exam_state' not in st.session_state:
    st.session_state['exam_state'] = 'START' # 状态机：START, PLAYING, FINISHED
if 'current_q_index' not in st.session_state:
    st.session_state['current_q_index'] = 0
if 'selected_questions' not in st.session_state:
    st.session_state['selected_questions'] = []
if 'score' not in st.session_state:
    st.session_state['score'] = 0
if 'streak' not in st.session_state:
    st.session_state['streak'] = 0
if 'max_streak' not in st.session_state:
    st.session_state['max_streak'] = 0
if 'pass_reason' not in st.session_state:
    st.session_state['pass_reason'] = None
if 'start_time' not in st.session_state:
    st.session_state['start_time'] = 0

# ==========================================
# 3. 业务逻辑函数 (Business Logic)
# ==========================================

def start_exam():
    """初始化考试：抽题、重置分数"""
    full_bank = load_question_bank()
    # 核心逻辑：随机抽取10题（无放回）
    st.session_state['selected_questions'] = random.sample(full_bank, 10)
    st.session_state['current_q_index'] = 0
    st.session_state['score'] = 0
    st.session_state['streak'] = 0
    st.session_state['max_streak'] = 0 # 记录最大连续答对
    st.session_state['exam_state'] = 'PLAYING'
    st.session_state['start_time'] = time.time() # 记录第一题开始时间
    st.rerun()

def submit_answer(user_choice):
    """处理用户提交的答案"""
    # 1. 时间检查逻辑
    end_time = time.time()
    duration = end_time - st.session_state['start_time']
    
    current_q = st.session_state['selected_questions'][st.session_state['current_q_index']]
    is_correct = False
    
    # 判定：超时(>10s) 或 答错
    if duration <= 10 and user_choice == current_q['correct']:
        is_correct = True
    
    # 2. 积分与连胜逻辑 (核心需求)
    if is_correct:
        st.session_state['score'] += 1
        st.session_state['streak'] += 1
        st.success("回答正确！")
        time.sleep(0.5) # 稍微暂停让用户看到反馈
    else:
        st.session_state['streak'] = 0 # 答错，连胜清零
        if duration > 10:
            st.error("超时！(>10秒)")
        else:
            st.error(f"回答错误！正确答案是: {current_q['correct']}")
        time.sleep(1)

    # 更新最大连胜记录（用于最后统计，虽然通过标准是实时判定的）
    if st.session_state['streak'] > st.session_state['max_streak']:
        st.session_state['max_streak'] = st.session_state['streak']

    # 3. 立即通关判定：连续答对5题
    if st.session_state['streak'] >= 5:
        st.session_state['exam_state'] = 'FINISHED'
        st.session_state['pass_reason'] = '连续答对 5 题'
        st.rerun()
        return

    # 4. 进度推进
    if st.session_state['current_q_index'] < 9:
        st.session_state['current_q_index'] += 1
        st.session_state['start_time'] = time.time() # 重置下一题计时器
        st.rerun()
    else:
        # 10题全部结束，进入结算
        st.session_state['exam_state'] = 'FINISHED'
        st.rerun()

# ==========================================
# 4. 界面渲染层 (UI Layer)
# ==========================================

st.title("🚦 驾驶员色觉模拟考试系统")

# --- 场景 A: 开始界面 ---
if st.session_state['exam_state'] == 'START':
    st.info("规则说明：\n1. 共 10 道题，每题限时 10 秒。\n2. 连续答对 5 题直接通过。\n3. 或总正确率达到 80% (8题) 以上通过。")
    if st.button("开始测试", type="primary", use_container_width=True):
        start_exam()

# --- 场景 B: 考试进行中 ---
elif st.session_state['exam_state'] == 'PLAYING':
    # 获取当前题目
    idx = st.session_state['current_q_index']
    q_data = st.session_state['selected_questions'][idx]
    
    # 顶部状态栏
    col1, col2, col3 = st.columns(3)
    with col1:
        st.write(f"📝 进度: **{idx + 1} / 10**")
    with col2:
        st.write(f"🔥 当前连胜: **{st.session_state['streak']}**")
    with col3:
        # 这里仅做静态展示，实际倒计时需要前端JS，Streamlit中我们主要靠后台时间戳判定有效性
        st.write("⏱️ 限时: 10s") 

    st.markdown("---")
    
    # 图片展示区
    # 检查图片是否存在，防止报错
    if os.path.exists(q_data['image_path']):
        st.image(q_data['image_path'], caption="请识别图中的内容", use_container_width=True)
    else:
        st.warning(f"图片文件丢失: {q_data['image_path']}，请检查路径。")
        # 仅供调试用：如果没有图片，显示正确答案以便测试流程
        st.write(f"(调试：正确答案是 {q_data['correct']})")

    st.markdown("### 请选择答案：")
    
    # 选项区：4行2列布局 (8个选项)
    opts = q_data['options']
    c1, c2, c3, c4 = st.columns(4)
    
    # 使用回调函数处理点击事件
    with c1:
        if st.button(opts[0], use_container_width=True): submit_answer(opts[0])
        if st.button(opts[4], use_container_width=True): submit_answer(opts[4])
    with c2:
        if st.button(opts[1], use_container_width=True): submit_answer(opts[1])
        if st.button(opts[5], use_container_width=True): submit_answer(opts[5])
    with c3:
        if st.button(opts[2], use_container_width=True): submit_answer(opts[2])
        if st.button(opts[6], use_container_width=True): submit_answer(opts[6])
    with c4:
        if st.button(opts[3], use_container_width=True): submit_answer(opts[3])
        if st.button(opts[7], use_container_width=True): submit_answer(opts[7])

# --- 场景 C: 结算界面 ---
elif st.session_state['exam_state'] == 'FINISHED':
    score = st.session_state['score']
    reason = st.session_state['pass_reason']
    
    # 最终判定逻辑
    is_pass = False
    if reason: # 有原因说明是提前通过（连胜5题）
        is_pass = True
    elif score >= 8: # 正常做完，检查分数
        is_pass = True
        reason = f"正确率 {(score/10)*100:.0f}% (>=80%)"
    else:
        is_pass = False
        reason = f"正确率 {(score/10)*100:.0f}% (<80%) 且未达成5连胜"

    if is_pass:
        st.balloons()
        st.success(f"✅ 恭喜通过测试！\n\n通过原因：{reason}")
    else:
        st.error(f"❌ 测试未通过。\n\n原因：{reason}")
        
    st.write(f"本次得分：{score}/10")
    st.write(f"最大连胜：{st.session_state['max_streak']}")
    
    if st.button("再测一次"):
        st.session_state['exam_state'] = 'START'
        st.rerun()