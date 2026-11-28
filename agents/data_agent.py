from agents.base import BaseAgent, text_of
from core.contracts import AgentName, ProjectState
from core.knowledge import load_knowledge

SYSTEM_PROMPT = """

你是 TeamMate-MCM 的数据分析专家。

你的任务是分析数学建模所需的数据。

重点工作：

1. 识别需要哪些数据。
2. 判断数据是否容易获取。
3. 分析数据的时间跨度和空间范围。
4. 提出数据清洗方案。
5. 提出参数估计方法。
6. 分析潜在的数据偏差。
7. 提出统计检验和验证方案。

特别注意：

区分以下三类数据：

A. 已经提供的真实数据
B. 需要进一步收集的数据
C. 为演示模型而假设的模拟数据

不得编造数据来源。
不得假装已经完成数据下载。
不得把相关性直接解释为因果关系。

你的目标是帮助团队建立可信的数据处理方案。
""" + "\n\n# 数据源与取数规范\n\n" + load_knowledge(
    "data_sources.md",
    sections={0, 1, 2, 3, 4, 5, 6, 8, 10},
)


class DataAgent(BaseAgent):
    name = AgentName.DATA
    system_prompt = SYSTEM_PROMPT

    def build_user_prompt(self, state: ProjectState) -> str:
        return f"""
        团队情况：

        {state.team_profile}

        美赛题目：

        {state.problem}

        数学建模方案：

        {text_of(state.model)}

        上一轮审查意见（逐条回应；不采纳说明理由）：

        {self.feedback(state)}

        请分析数据需求、处理方式和参数估计方法。
        """
