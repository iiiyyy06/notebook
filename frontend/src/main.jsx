import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const ACCESS_PASSWORD = "admin";
const AUTH_KEY = "study-record-unlocked";
const API_BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";

const EMPTY_SUMMARY = {
  total: 0,
  correct: 0,
  wrong: 0,
  unattempted: 0,
  accuracy: 0,
  wrong_numbers: {}
};

const REVIEW_FILTERS = {
  everWrong: "曾经错过",
  latestWrong: "最近一次错误",
  unattempted: "未做题目"
};

function resultLabel(result) {
  return {
    correct: "正确",
    wrong: "错误",
    unattempted: "未做"
  }[result];
}

async function api(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers ?? {})
    }
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.detail || `请求失败：${response.status}`);
  }

  if (response.status === 204) return null;
  return response.json();
}

function App() {
  const [isUnlocked, setIsUnlocked] = useState(() => sessionStorage.getItem(AUTH_KEY) === "true");
  const [subjects, setSubjects] = useState([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState(null);
  const [selectedWorkbookId, setSelectedWorkbookId] = useState(null);
  const [workbookSnapshot, setWorkbookSnapshot] = useState(null);
  const [activeSectionId, setActiveSectionId] = useState(null);
  const [chapter, setChapter] = useState("");
  const [startPage, setStartPage] = useState("");
  const [choiceRange, setChoiceRange] = useState("");
  const [answerText, setAnswerText] = useState("");
  const [wrongMarks, setWrongMarks] = useState("");
  const [writtenRange, setWrittenRange] = useState("");
  const [activeFilter, setActiveFilter] = useState(null);
  const [notice, setNotice] = useState("");
  const [isBusy, setIsBusy] = useState(false);
  const importInputRef = useRef(null);

  const selectedSubject = subjects.find((subject) => subject.id === selectedSubjectId) ?? null;
  const selectedWorkbook = selectedSubject?.workbooks.find((workbook) => workbook.id === selectedWorkbookId) ?? null;
  const sections = workbookSnapshot?.sections ?? [];
  const activeSection = sections.find((section) => section.id === activeSectionId) ?? sections.at(-1) ?? null;
  const questions = activeSection?.questions ?? [];
  const everWrongQuestions = questions.filter((question) => question.ever_wrong || question.attempts.includes("wrong"));
  const filteredQuestions = questions.filter((question) => {
    if (activeFilter === "everWrong") return question.ever_wrong || question.attempts.includes("wrong");
    if (activeFilter === "latestWrong") return question.latest_result === "wrong";
    if (activeFilter === "unattempted") return question.latest_result === "unattempted";
    return true;
  });
  const choiceQuestions = filteredQuestions.filter((question) => question.question_type === "choice");
  const writtenQuestions = filteredQuestions.filter((question) => question.question_type === "written");
  const summary = activeSection?.summary ?? EMPTY_SUMMARY;
  const filterLabel = activeFilter ? REVIEW_FILTERS[activeFilter] : "";

  const crumb = useMemo(() => {
    const subjectName = selectedSubject?.name ?? "未选择科目";
    const workbookName = selectedWorkbook?.name ?? "未选择习题册";
    return `${subjectName} / ${workbookName} / 快速录入`;
  }, [selectedSubject, selectedWorkbook]);

  useEffect(() => {
    if (isUnlocked) {
      loadSubjects();
    }
  }, [isUnlocked]);

  const withBusy = async (task) => {
    setIsBusy(true);
    setNotice("");
    try {
      await task();
    } catch (error) {
      setNotice(error.message);
    } finally {
      setIsBusy(false);
    }
  };

  const loadSubjects = async (preferredWorkbookId = selectedWorkbookId, preferredSectionId = activeSectionId) => {
    const data = await api("/subjects");
    setSubjects(data);

    const flatWorkbooks = data.flatMap((subject) =>
      subject.workbooks.map((workbook) => ({ ...workbook, subjectId: subject.id }))
    );
    const nextWorkbook = flatWorkbooks.find((workbook) => workbook.id === preferredWorkbookId) ?? flatWorkbooks[0];

    if (!nextWorkbook) {
      setSelectedSubjectId(data[0]?.id ?? null);
      setSelectedWorkbookId(null);
      setWorkbookSnapshot(null);
      setActiveSectionId(null);
      setActiveFilter(null);
      return;
    }

    setSelectedSubjectId(nextWorkbook.subjectId);
    setSelectedWorkbookId(nextWorkbook.id);
    await loadWorkbook(nextWorkbook.id, preferredSectionId);
  };

  const loadWorkbook = async (workbookId, preferredSectionId = activeSectionId) => {
    const snapshot = await api(`/workbooks/${workbookId}`);
    setWorkbookSnapshot(snapshot);
    const preferredSection = snapshot.sections.find((section) => section.id === preferredSectionId) ?? null;
    const lastSection = snapshot.sections.at(-1) ?? null;
    const nextSection = preferredSection ?? lastSection;
    setActiveSectionId(nextSection?.id ?? null);
    if (!preferredSectionId) resetDraftFields();
  };

  const resetDraftFields = () => {
    setChapter("");
    setStartPage("");
    setChoiceRange("");
    setAnswerText("");
    setWrongMarks("");
    setWrittenRange("");
  };

  const addSubject = () => {
    const name = window.prompt("科目名称");
    if (!name?.trim()) return;
    withBusy(async () => {
      const subject = await api("/subjects", {
        method: "POST",
        body: JSON.stringify({ name: name.trim() })
      });
      setSelectedSubjectId(subject.id);
      await loadSubjects();
      setNotice("科目已添加。");
    });
  };

  const editSubject = (subject) => {
    const name = window.prompt("修改科目名称", subject.name);
    if (!name?.trim() || name.trim() === subject.name) return;
    withBusy(async () => {
      await api(`/subjects/${subject.id}`, {
        method: "PUT",
        body: JSON.stringify({ name: name.trim() })
      });
      await loadSubjects(selectedWorkbookId, activeSectionId);
      setNotice("科目已更新。");
    });
  };

  const deleteSubject = (subject) => {
    if (!window.confirm(`删除科目「${subject.name}」？这个科目下的习题册会一起隐藏。`)) return;
    withBusy(async () => {
      await api(`/subjects/${subject.id}`, { method: "DELETE" });
      await loadSubjects(null, null);
      setNotice("科目已删除。");
    });
  };

  const addWorkbook = (subjectId) => {
    const name = window.prompt("习题册名称");
    if (!name?.trim()) return;
    withBusy(async () => {
      const workbook = await api(`/subjects/${subjectId}/workbooks`, {
        method: "POST",
        body: JSON.stringify({ name: name.trim() })
      });
      setSelectedSubjectId(subjectId);
      setSelectedWorkbookId(workbook.id);
      await loadSubjects(workbook.id);
      setNotice("习题册已添加。");
    });
  };

  const editWorkbook = (workbook) => {
    const name = window.prompt("修改习题册名称", workbook.name);
    if (!name?.trim() || name.trim() === workbook.name) return;
    withBusy(async () => {
      await api(`/workbooks/${workbook.id}`, {
        method: "PUT",
        body: JSON.stringify({ name: name.trim() })
      });
      await loadSubjects(selectedWorkbookId, activeSectionId);
      setNotice("习题册已更新。");
    });
  };

  const deleteWorkbook = (workbook) => {
    if (!window.confirm(`删除习题册「${workbook.name}」？相关小节会一起隐藏。`)) return;
    withBusy(async () => {
      await api(`/workbooks/${workbook.id}`, { method: "DELETE" });
      await loadSubjects(null, null);
      setNotice("习题册已删除。");
    });
  };

  const selectWorkbook = (subjectId, workbookId) => {
    setSelectedSubjectId(subjectId);
    setSelectedWorkbookId(workbookId);
    setActiveFilter(null);
    withBusy(async () => {
      await loadWorkbook(workbookId, null);
    });
  };

  const selectSection = (section) => {
    setActiveSectionId(section.id);
    setChapter(section.chapter_code);
    setStartPage(section.start_page);
    setChoiceRange("");
    setAnswerText("");
    setWrongMarks("");
    setWrittenRange("");
  };

  const toggleFilter = (filter) => {
    setActiveFilter((current) => (current === filter ? null : filter));
  };

  const createCurrentSection = async () => {
    if (!selectedWorkbookId) {
      throw new Error("请先添加或选择一个习题册。");
    }
    if (!chapter.trim() || !startPage.trim()) {
      throw new Error("章节号和起始页码都要填写。");
    }

    const matchesActive =
      activeSection?.chapter_code === chapter.trim() && activeSection?.start_page === startPage.trim();
    if (matchesActive) return activeSection.id;

    const section = await api("/sections", {
      method: "POST",
      body: JSON.stringify({
        workbook_id: selectedWorkbookId,
        chapter_code: chapter.trim(),
        start_page: startPage.trim()
      })
    });
    setActiveSectionId(section.id);
    return section.id;
  };

  const saveSection = () => {
    withBusy(async () => {
      const sectionId = await createCurrentSection();
      await loadSubjects(selectedWorkbookId, sectionId);
      setNotice("小节已保存。");
    });
  };

  const addChoiceGroup = () => {
    withBusy(async () => {
      const sectionId = await createCurrentSection();
      await api(`/sections/${sectionId}/choice-groups`, {
        method: "POST",
        body: JSON.stringify({
          question_range: choiceRange,
          answer_text: answerText,
          wrong_marks: wrongMarks
        })
      });
      await loadSubjects(selectedWorkbookId, sectionId);
      setNotice("选择题已写入。");
    });
  };

  const addWrittenGroup = () => {
    withBusy(async () => {
      const sectionId = await createCurrentSection();
      await api(`/sections/${sectionId}/written-groups`, {
        method: "POST",
        body: JSON.stringify({ question_range: writtenRange })
      });
      await loadSubjects(selectedWorkbookId, sectionId);
      setNotice("简答题已写入。");
    });
  };

  const updateQuestion = (questionId, result) => {
    withBusy(async () => {
      await api(`/questions/${questionId}`, {
        method: "PATCH",
        body: JSON.stringify({ result })
      });
      await loadWorkbook(selectedWorkbookId, activeSectionId);
      setNotice("结果已更新。");
    });
  };

  const exportBackup = () => {
    withBusy(async () => {
      const backup = await api("/backup");
      const blob = new Blob([JSON.stringify(backup, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      const date = new Date().toISOString().slice(0, 10);
      link.href = url;
      link.download = `study-record-backup-${date}.json`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      setNotice("完整备份已导出。");
    });
  };

  const importBackup = (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    if (!window.confirm("导入会覆盖当前本地数据，确定继续吗？")) return;

    withBusy(async () => {
      const data = JSON.parse(await file.text());
      await api("/backup", {
        method: "POST",
        body: JSON.stringify({ data })
      });
      setActiveFilter(null);
      await loadSubjects(null, null);
      setNotice("备份已导入。");
    });
  };

  const unlock = (password) => {
    if (password !== ACCESS_PASSWORD) return false;
    sessionStorage.setItem(AUTH_KEY, "true");
    setIsUnlocked(true);
    return true;
  };

  const lock = () => {
    sessionStorage.removeItem(AUTH_KEY);
    setIsUnlocked(false);
  };

  if (!isUnlocked) {
    return <LoginScreen onUnlock={unlock} />;
  }

  return (
    <div className="app-shell">
      <aside className="rail">
        <div className="brand">
          <div className="mark" />
          <div>
            <strong>研习记录</strong>
            <span>本地题册复习工具</span>
          </div>
        </div>

        <Nav
          subjects={subjects}
          selectedWorkbookId={selectedWorkbookId}
          onAddSubject={addSubject}
          onEditSubject={editSubject}
          onDeleteSubject={deleteSubject}
          onAddWorkbook={addWorkbook}
          onEditWorkbook={editWorkbook}
          onDeleteWorkbook={deleteWorkbook}
          onSelectWorkbook={selectWorkbook}
        />

        <SectionList
          sections={sections}
          activeSectionId={activeSectionId}
          selectedWorkbook={selectedWorkbook}
          onSelectSection={selectSection}
        />

        <section className="rail-section">
          <div className="rail-heading">快捷筛选</div>
          <button
            className={`book ${activeFilter === "everWrong" ? "active" : ""}`}
            onClick={() => toggleFilter("everWrong")}
            disabled={!activeSection}
          >
            <span>曾经错过</span>
            <small>{everWrongQuestions.length}</small>
          </button>
          <button
            className={`book ${activeFilter === "latestWrong" ? "active" : ""}`}
            onClick={() => toggleFilter("latestWrong")}
            disabled={!activeSection}
          >
            <span>最近一次错误</span>
            <small>{summary.wrong}</small>
          </button>
          <button
            className={`book ${activeFilter === "unattempted" ? "active" : ""}`}
            onClick={() => toggleFilter("unattempted")}
            disabled={!activeSection}
          >
            <span>未做题目</span>
            <small>{summary.unattempted}</small>
          </button>
        </section>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <div className="crumb">{crumb}</div>
            <h1>录入一个小节</h1>
          </div>
          <div className="actions">
            <button className="secondary" onClick={lock}>锁定</button>
            <button className="secondary" onClick={() => importInputRef.current?.click()} disabled={isBusy}>导入备份</button>
            <button className="secondary" onClick={exportBackup} disabled={isBusy}>导出完整备份</button>
            <button className="primary" disabled>导出复习 PDF</button>
            <input
              ref={importInputRef}
              className="file-input"
              type="file"
              accept="application/json,.json"
              onChange={importBackup}
            />
          </div>
        </header>

        {notice ? <div className="notice">{notice}</div> : null}
        {isBusy ? <div className="notice subtle">正在保存...</div> : null}
        {activeFilter ? (
          <div className="filter-banner">
            <span>筛选：{filterLabel}，当前显示 {filteredQuestions.length} / {questions.length} 题。</span>
            <button className="secondary small-button" onClick={() => setActiveFilter(null)}>取消筛选</button>
          </div>
        ) : null}

        <SectionInfo
          chapter={chapter}
          startPage={startPage}
          onChapterChange={setChapter}
          onStartPageChange={setStartPage}
          onSave={saveSection}
          disabled={isBusy}
        />
        <ChoiceEntry
          questions={choiceQuestions}
          questionRange={choiceRange}
          answerText={answerText}
          wrongMarks={wrongMarks}
          onQuestionRangeChange={setChoiceRange}
          onAnswerTextChange={setAnswerText}
          onWrongMarksChange={setWrongMarks}
          onAdd={addChoiceGroup}
          onChange={updateQuestion}
          disabled={isBusy}
        />
        <WrittenEntry
          questions={writtenQuestions}
          questionRange={writtenRange}
          onQuestionRangeChange={setWrittenRange}
          onAdd={addWrittenGroup}
          onChange={updateQuestion}
          disabled={isBusy}
        />
      </main>

      <StatsPanel summary={summary} section={activeSection} snapshot={workbookSnapshot} />
    </div>
  );
}

function LoginScreen({ onUnlock }) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  const submit = (event) => {
    event.preventDefault();
    const ok = onUnlock(password.trim());
    if (!ok) {
      setError("访问密码不正确");
      setPassword("");
    }
  };

  return (
    <main className="login-screen">
      <section className="login-panel">
        <div className="brand login-brand">
          <div className="mark" />
          <div>
            <strong>研习记录</strong>
            <span>本地题册复习工具</span>
          </div>
        </div>
        <form className="login-form" onSubmit={submit}>
          <label>
            访问密码
            <input
              autoFocus
              type="password"
              value={password}
              onChange={(event) => {
                setPassword(event.target.value);
                setError("");
              }}
              placeholder="输入访问密码"
            />
          </label>
          {error ? <p className="login-error">{error}</p> : <p className="login-hint">输入后进入本地学习记录页面。</p>}
          <button className="primary login-submit" type="submit">进入</button>
        </form>
      </section>
    </main>
  );
}

function Nav({
  subjects,
  selectedWorkbookId,
  onAddSubject,
  onEditSubject,
  onDeleteSubject,
  onAddWorkbook,
  onEditWorkbook,
  onDeleteWorkbook,
  onSelectWorkbook
}) {
  const [openMenuKey, setOpenMenuKey] = useState(null);

  useEffect(() => {
    const closeMenu = () => setOpenMenuKey(null);
    window.addEventListener("click", closeMenu);
    return () => window.removeEventListener("click", closeMenu);
  }, []);

  const toggleMenu = (event, key) => {
    event.stopPropagation();
    setOpenMenuKey((current) => (current === key ? null : key));
  };

  const runMenuAction = (action) => {
    setOpenMenuKey(null);
    action();
  };

  return (
    <section className="rail-section">
      <div className="rail-heading">
        <span>科目</span>
        <button className="icon-button" onClick={onAddSubject}>+</button>
      </div>
      {subjects.length ? (
        subjects.map((subject) => (
          <div className="subject" key={subject.id}>
            <div className="subject-title">
              <span>{subject.name}</span>
              <div className="menu-wrap">
                <button
                  className="menu-trigger"
                  title="科目操作"
                  onClick={(event) => toggleMenu(event, `subject-${subject.id}`)}
                >
                  ⋯
                </button>
                {openMenuKey === `subject-${subject.id}` ? (
                  <ActionMenu
                    items={[
                      { label: "添加习题册", onClick: () => runMenuAction(() => onAddWorkbook(subject.id)) },
                      { label: "重命名科目", onClick: () => runMenuAction(() => onEditSubject(subject)) },
                      { label: "删除科目", danger: true, onClick: () => runMenuAction(() => onDeleteSubject(subject)) }
                    ]}
                  />
                ) : null}
              </div>
            </div>
            {subject.workbooks.map((workbook) => (
              <div
                className={`book workbook-link ${workbook.id === selectedWorkbookId ? "active" : ""}`}
                key={workbook.id}
                onClick={() => {
                  setOpenMenuKey(null);
                  onSelectWorkbook(subject.id, workbook.id);
                }}
                role="button"
                tabIndex={0}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    setOpenMenuKey(null);
                    onSelectWorkbook(subject.id, workbook.id);
                  }
                }}
              >
                <span className="book-name">{workbook.name}</span>
                <div className="book-meta">
                  <small>{workbook.sections} 小节</small>
                  <div className="menu-wrap">
                    <button
                      className="menu-trigger"
                      title="习题册操作"
                      onClick={(event) => toggleMenu(event, `workbook-${workbook.id}`)}
                    >
                      ⋯
                    </button>
                    {openMenuKey === `workbook-${workbook.id}` ? (
                      <ActionMenu
                        items={[
                          { label: "重命名习题册", onClick: () => runMenuAction(() => onEditWorkbook(workbook)) },
                          {
                            label: "删除习题册",
                            danger: true,
                            onClick: () => runMenuAction(() => onDeleteWorkbook(workbook))
                          }
                        ]}
                      />
                    ) : null}
                  </div>
                </div>
              </div>
            ))}
          </div>
        ))
      ) : (
        <div className="empty-state">先点右上角 + 添加一个科目。</div>
      )}
    </section>
  );
}

function ActionMenu({ items }) {
  return (
    <div className="action-menu" onClick={(event) => event.stopPropagation()}>
      {items.map((item) => (
        <button className={item.danger ? "danger" : ""} key={item.label} onClick={item.onClick}>
          {item.label}
        </button>
      ))}
    </div>
  );
}

function SectionList({ sections, activeSectionId, selectedWorkbook, onSelectSection }) {
  return (
    <section className="rail-section">
      <div className="rail-heading">小节</div>
      {!selectedWorkbook ? (
        <div className="empty-state">先选择一个习题册。</div>
      ) : sections.length ? (
        <div className="section-list">
          {sections.map((section) => (
            <button
              className={`book section-link ${section.id === activeSectionId ? "active" : ""}`}
              key={section.id}
              onClick={() => onSelectSection(section)}
            >
              <span>{section.chapter_code} / {section.start_page}</span>
              <small>{section.summary.total} 题</small>
            </button>
          ))}
        </div>
      ) : (
        <div className="empty-state">这个习题册还没有小节。</div>
      )}
    </section>
  );
}

function SectionInfo({ chapter, startPage, onChapterChange, onStartPageChange, onSave, disabled }) {
  return (
    <section className="section">
      <div className="section-head">
        <div>
          <h2>小节信息</h2>
          <p className="hint">只记录定位与结果，不录题干。之后看题时回电子书起始页。</p>
        </div>
      </div>
      <div className="form-grid">
        <label>
          章节号
          <input
            value={chapter}
            onChange={(event) => onChapterChange(event.target.value)}
            placeholder="如 1.1.4"
          />
        </label>
        <label>
          小节起始页码
          <input
            value={startPage}
            onChange={(event) => onStartPageChange(event.target.value)}
            placeholder="如 P37"
          />
        </label>
        <button className="secondary" onClick={onSave} disabled={disabled}>保存小节</button>
      </div>
    </section>
  );
}

function ChoiceEntry({
  questions,
  questionRange,
  answerText,
  wrongMarks,
  onQuestionRangeChange,
  onAnswerTextChange,
  onWrongMarksChange,
  onAdd,
  onChange,
  disabled
}) {
  return (
    <section className="section">
      <div className="section-head">
        <div>
          <h2>添加题型分组</h2>
          <p className="hint">选择题批量解析答案；错题速记里写 3D、8A 这种即可。</p>
        </div>
        <div className="type-switch">
          <button className="active">选择题</button>
          <button>简答题</button>
        </div>
      </div>
      <div className="entry-grid choice-grid">
        <label>
          题号范围
          <input
            value={questionRange}
            onChange={(event) => onQuestionRangeChange(event.target.value)}
            placeholder="如 1-14"
          />
        </label>
        <label>
          标准答案
          <input
            value={answerText}
            onChange={(event) => onAnswerTextChange(event.target.value)}
            placeholder="如 1-5 CDADB 6-10 CBBCA"
          />
        </label>
        <button className="secondary" onClick={onAdd} disabled={disabled}>写入选择题</button>
      </div>
      <div className="entry-grid">
        <label>
          错题速记
          <input
            value={wrongMarks}
            onChange={(event) => onWrongMarksChange(event.target.value)}
            placeholder="如 3D, 8A, 12C"
          />
        </label>
        <label>
          备注
          <input placeholder="后续增加逐题备注编辑" readOnly />
        </label>
      </div>
      <QuestionTable questions={questions} type="choice" onChange={onChange} disabled={disabled} />
    </section>
  );
}

function WrittenEntry({ questions, questionRange, onQuestionRangeChange, onAdd, onChange, disabled }) {
  return (
    <section className="section">
      <div className="section-head">
        <div>
          <h2>简答题分组预览</h2>
          <p className="hint">没有标准答案输入框，每题只保留结果、备注和多次作答历史。</p>
        </div>
      </div>
      <div className="entry-grid written-grid">
        <label>
          题号范围
          <input
            value={questionRange}
            onChange={(event) => onQuestionRangeChange(event.target.value)}
            placeholder="如 1-3"
          />
        </label>
        <button className="secondary" onClick={onAdd} disabled={disabled}>写入简答题</button>
      </div>
      <QuestionTable questions={questions} type="written" onChange={onChange} disabled={disabled} />
    </section>
  );
}

function QuestionTable({ questions, type, onChange, disabled }) {
  if (!questions.length) {
    return <div className="empty-state table-empty">这个小节还没有{type === "choice" ? "选择题" : "简答题"}记录。</div>;
  }

  return (
    <div className="preview-table">
      <div className="row header">
        <div className="cell">题号</div>
        <div className="cell">答案 / 备注</div>
        <div className="cell">最近结果</div>
        <div className="cell">次数</div>
      </div>
      {questions.map((question) => (
        <div className="row" key={`${type}-${question.number}`}>
          <div className="cell">{question.number}</div>
          <div className="cell">
            {question.answer ? `标准 ${question.answer}` : ""}
            {question.note ? `${question.answer ? "，" : ""}${question.note}` : ""}
            {!question.answer && !question.note ? "无" : ""}
          </div>
          <div className="cell">
            <select
              value={question.latest_result}
              onChange={(event) => onChange(question.id, event.target.value)}
              disabled={disabled}
            >
              <option value="correct">正确</option>
              <option value="wrong">错误</option>
              <option value="unattempted">未做</option>
            </select>
          </div>
          <div className="cell">
            <span className={`status ${question.latest_result}`}>{question.attempts.length} 刷</span>
          </div>
        </div>
      ))}
    </div>
  );
}

function StatsPanel({ summary, section, snapshot }) {
  const wrongChoice = summary.wrong_numbers.choice ?? [];
  const wrongWritten = summary.wrong_numbers.written ?? [];
  const title = section ? `${section.chapter_code} 小节统计` : "小节统计";
  const exportTitle = snapshot && section ? `${snapshot.subject.name} / ${snapshot.workbook.name} / ${section.chapter_code}` : "尚未选择小节";
  const recentWrong = section?.questions.filter((question) => question.latest_result === "wrong").slice(0, 4) ?? [];

  return (
    <aside className="side">
      <section className="side-block">
        <h2>{title}</h2>
        <p className="hint">按最近一次结果统计，不展示图表。</p>
        <div className="stat-list">
          <Stat label="总题数" value={summary.total} />
          <Stat label="正确率" value={`${summary.accuracy}%`} />
          <Stat label="错误数" value={summary.wrong} tone="bad" />
          <Stat label="未做" value={summary.unattempted} />
        </div>
        <WrongNumbers label="选择题" numbers={wrongChoice} />
        <WrongNumbers label="简答题" numbers={wrongWritten} />
      </section>

      <section className="side-block">
        <h2>二刷记录</h2>
        <p className="hint">默认显示最近错误题，需要时后面再展开历史。</p>
        <div className="timeline">
          {recentWrong.length ? (
            recentWrong.map((question) => (
              <div className="timeline-item" key={question.id}>
                <time>{question.question_type === "choice" ? "选择题" : "简答题"}</time>
                <div>{question.number}：最近一次{resultLabel(question.latest_result)}，已记录 {question.attempts.length} 刷。</div>
              </div>
            ))
          ) : (
            <div className="empty-state">暂无错误题。</div>
          )}
        </div>
      </section>

      <section className="side-block">
        <h2>PDF 讲义预览</h2>
        <div className="export-preview">
          <h3>{exportTitle}</h3>
          <p>起始页码：{section?.start_page ?? "-"}</p>
          <p>正确率：{summary.accuracy}%，错误题：选择 {wrongChoice.join("、") || "无"}；简答 {wrongWritten.join("、") || "无"}</p>
          <p>筛选条件：曾经错过 + 最近一次错误。</p>
        </div>
      </section>
    </aside>
  );
}

function Stat({ label, value, tone }) {
  return (
    <div className="stat">
      <span>{label}</span>
      <b className={tone === "bad" ? "bad-number" : ""}>{value}</b>
    </div>
  );
}

function WrongNumbers({ label, numbers }) {
  return (
    <div className="wrong-line">
      <span>{label}</span>
      <div className="chips">
        {numbers.length ? numbers.map((number) => <span className="chip" key={number}>{number}</span>) : <span className="chip">无</span>}
      </div>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
