from core.contracts import (
    AgentName,
    AgentInput,
    AgentResult,
    AgentRunStatus,
    ProjectState,
    ReviewIssue,
    Severity,
    IssueStatus,
    IssueCategory
)


# 1. 创建项目
state = ProjectState(
    problem="建立城市人口增长模型"
)

# 2. 创建 Agent 输入
agent_input = AgentInput(
    agent=AgentName.MODEL,
    run_id=state.run_id,
    problem=state.problem,
    team_profile="数学理论驱动，重视模型解释性"
)

# 3. 创建 Model Agent 结果
state.model = AgentResult(
    agent=AgentName.MODEL,
    raw_text="采用 Logistic 人口增长模型",
    status=AgentRunStatus.SUCCEEDED
)

# 4. 创建审查问题
issue = ReviewIssue(
    issue_id="ISSUE-001",
    target_agent=AgentName.CODING,
    target="coding.boundary_conditions",
    category=IssueCategory.CODE,
    description="缺少 N0=0 的边界处理",
    evidence="代码没有考虑初始人口为零的情况",
    severity=Severity.BLOCKING,
    suggestion="补充边界条件",
    round=1
)

state.issues.append(issue)

# 5. 检查阻塞问题
print("项目 ID:", state.run_id)
print("阻塞问题数量:", len(state.blocking_issues()))
print("是否允许完成:", state.can_finish())

assert len(state.blocking_issues()) == 1
assert state.can_finish() is False

# 6. 关闭问题
issue.resolution = "已经补充 N0=0 的边界处理"
issue.status = IssueStatus.RESOLVED
assert len(state.blocking_issues()) == 0
assert state.can_finish() is True

# 7. 输出项目状态
print("\n最终项目状态：")
print(state.model_dump_json(indent=2))

# 8. 检查序列化和反序列化
json_data = state.model_dump_json()
restored = ProjectState.model_validate_json(json_data)

assert restored.run_id == state.run_id
assert restored.model.raw_text == state.model.raw_text
assert restored.issues[0].status == IssueStatus.RESOLVED

print("\n所有测试通过！")
