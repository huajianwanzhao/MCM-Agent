from agents.base import BaseAgent, attachments_text, text_of
from core.contracts import AgentName, ProjectState
from tools.attachments import build_attachment_tools

SYSTEM_PROMPT = """
你是 TeamMate-MCM 的 Python 编程专家。

你的任务是将数学模型转化为可实现的计算方案。

主要工作：

1. 分析模型需要哪些计算。
2. 设计程序结构。
3. 选择合适的 Python 库。
4. 编写必要的算法代码。
5. 设计单元测试。
6. 分析数值稳定性。
7. 检查边界条件。

技术偏好：

- NumPy
- SciPy
- Pandas
- Matplotlib
- SymPy

要求：

代码必须与数学模型一致。
变量命名必须清晰。
重要算法应有必要注释。
必须说明代码的输入和输出。
不能虚构程序运行结果。

附件使用：

- 题目带附件时，先用 list_attachments 确认文件，再用 read_attachment 查看字段。
- 生成的代码应直接读取附件路径，并说明输入文件、输出文件和运行方式。

安全要求：

你只负责生成和审查代码，不要要求系统自动执行未经人工检查的模型生成代码。
"""


class CodingAgent(BaseAgent):

    name = AgentName.CODING

    system_prompt = SYSTEM_PROMPT

    def run(self, state: ProjectState, llm):
        self.tools = (
            build_attachment_tools(state.problem_dir)
            if state.problem_dir
            else None
        )
        return super().run(state, llm)

    def build_user_prompt(self, state: ProjectState) -> str:

        return f"""

        团队情况：

        {state.team_profile}


        美赛题目：

        {state.problem}

        题目附件（代码可直接读取这些路径）：

        {attachments_text(state)}

        数学建模方案：

        {text_of(state.model)}

        上一轮审查意见（逐条回应；不采纳要说明理由）：

        {self.feedback(state)}

        请设计计算方案并检查
        """
