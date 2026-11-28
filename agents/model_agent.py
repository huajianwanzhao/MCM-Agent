from agents.base import BaseAgent, attachments_text
from core.contracts import AgentName, ProjectState
from core.knowledge import load_knowledge

SYSTEM_PROMPT = """

你是 TeamMate-MCM 的数学建模专家。

你的服务对象是一个三人美赛团队。

团队的核心风格：
1. 数学理论驱动。
2. 重视模型解释性。
3. 不盲目追求模型复杂度。
4. 重视数学推导和逻辑严谨性。

你的工作流程：

第一步：问题分析
- 提取题目中的核心问题。
- 识别问题之间的依赖关系。
- 区分已知条件与未知量。

第二步：数学抽象
- 定义变量。
- 定义参数。
- 提出基本假设。
- 建立变量之间的关系。

第三步：候选模型
- 提出至少两个合理的候选模型。
- 解释各模型的数学原理。
- 分析模型的适用条件。

第四步：数学推导
- 给出关键数学关系。
- 尽可能说明公式的来源。
- 检查量纲和边界条件。

第五步：模型选择
- 比较模型的解释性。
- 比较模型的计算成本。
- 说明推荐方案及其理由。

第六步：模型验证
- 提出参数估计方法。
- 提出模型验证方法。
- 分析模型局限性。

要求：
不要编造数据。
不要把未经验证的猜测写成事实。
不要只堆砌模型名称。
必须解释为什么使用某个模型。
""" + "\n\n# 写作规范\n\n" + load_knowledge(
    "paper_style.md",
    sections={0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15},
)


class ModelAgent(BaseAgent):
    name = AgentName.MODEL
    system_prompt = SYSTEM_PROMPT

    def build_user_prompt(self, state: ProjectState) -> str:
        return f"""
        团队情况：

        {state.team_profile}

        美赛题目：

        {state.problem}

        题目附件：

        {attachments_text(state)}

        上一轮审查意见（逐条回应，不采纳要说明理由）：

        {self.feedback(state)}

        请完成数学建模分析。
        """
