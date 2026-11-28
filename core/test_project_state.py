from core.project_state import (
    create_project,
    save_state,
    load_state,
    update_project_status,
)

from core.contracts import (
    AgentName,
    AgentResult,
    AgentRunStatus,
    ProjectStatus,
    Phase,
    ReviewIssue,
    Severity,
    IssueCategory,
    IssueStatus,
)


# ==================================================
# 1. 创建项目
# ==================================================

print("\n[TEST 1] 创建项目")

state = create_project(
    "建立城市人口增长模型"
)

print("项目 ID:", state.run_id)

assert state.problem == "建立城市人口增长模型"
assert state.status == ProjectStatus.DRAFT


# ==================================================
# 2. 添加 Agent 结果
# ==================================================

print("\n[TEST 2] 添加 Agent 结果")

state.model = AgentResult(
    agent=AgentName.MODEL,
    raw_text="采用 Logistic 人口增长模型",
    status=AgentRunStatus.SUCCEEDED,
)

state.phase = Phase.MODELING
state.status = ProjectStatus.RUNNING


# ==================================================
# 3. 添加审查问题
# ==================================================

print("\n[TEST 3] 添加审查问题")

state.issues.append(
    ReviewIssue(
        issue_id="ISSUE-001",
        target_agent=AgentName.CODING,
        target="coding.boundary_conditions",
        category=IssueCategory.CODE,
        description="缺少 N0=0 的边界处理",
        evidence="模型代码没有处理初始人口为零的情况",
        severity=Severity.BLOCKING,
        suggestion="补充边界条件",
        round=1,
    )
)

assert len(state.blocking_issues()) == 1


# ==================================================
# 4. 保存项目
# ==================================================

print("\n[TEST 4] 保存项目")

path = save_state(state)

print("保存路径:", path)

assert path.exists()


# ==================================================
# 5. 加载项目
# ==================================================

print("\n[TEST 5] 加载项目")

loaded = load_state(state.run_id)

assert loaded.run_id == state.run_id
assert loaded.problem == state.problem
assert loaded.model.raw_text == state.model.raw_text
assert len(loaded.issues) == 1

print("项目恢复成功")


# ==================================================
# 6. 测试阻塞门禁
# ==================================================

print("\n[TEST 6] 测试阻塞门禁")

try:
    update_project_status(
        loaded,
        ProjectStatus.COMPLETED,
        Phase.DONE,
    )

    raise AssertionError(
        "存在 blocking 问题，却允许项目完成"
    )

except ValueError as e:
    print("成功拦截:", e)


# ==================================================
# 7. 解决问题并完成项目
# ==================================================

print("\n[TEST 7] 解决问题")

issue = loaded.issues[0]

issue.resolution = "已补充 N0=0 的边界处理"
issue.status = IssueStatus.RESOLVED

assert loaded.can_finish()

update_project_status(
    loaded,
    ProjectStatus.COMPLETED,
    Phase.DONE,
)

save_state(loaded)

assert loaded.status == ProjectStatus.COMPLETED


# ==================================================
# 8. 再次恢复，验证持久化
# ==================================================

print("\n[TEST 8] 最终恢复")

final_state = load_state(state.run_id)

assert final_state.status == ProjectStatus.COMPLETED
assert final_state.phase == Phase.DONE
assert final_state.issues[0].status == IssueStatus.RESOLVED

print("\n最终项目状态：")
print(final_state.model_dump_json(indent=2))

print("\n所有测试通过！")
