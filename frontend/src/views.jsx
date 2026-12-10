function Stat({ label, value, tone }) {
  return (
    <div className={`stat ${tone || ""}`}>
      <span className="muted small">{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

const Badge = ({ ok, children }) => <span className={`badge ${ok ? "good" : "bad"}`}>{children}</span>;

export function Marks({ data }) {
  const { courses, summary } = data;
  const semesters = [...summary.sgpa].reverse(); // latest semester first

  return (
    <>
      <div className="stats">
        <Stat label="CGPA" value={summary.cgpa.toFixed(2)} />
        {semesters.map((s) => (
          <Stat key={s.semester} label={`SGPA · Sem ${s.semester}`} value={s.sgpa.toFixed(2)} />
        ))}
        <Stat label="Overall %" value={`${summary.percentage}%`} />
        <Stat label="Backlogs" value={summary.backlogs} tone={summary.backlogs ? "bad" : "good"} />
      </div>

      {semesters.map(({ semester }) => (
        <section key={semester} className="card">
          <h2>Semester {semester}</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Course</th>
                  <th>Credits</th>
                  <th>CIE 1 /25</th>
                  <th>CIE 2 /25</th>
                  <th>SEE /50</th>
                  <th>Total /100</th>
                  <th>%</th>
                  <th>Grade</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {courses
                  .filter((c) => c.semester === semester)
                  .map((c) => (
                    <tr key={c.code}>
                      <td>
                        <strong>{c.code}</strong>
                        <div className="muted small">{c.name}</div>
                      </td>
                      <td>{c.credits}</td>
                      <td>{c.cie1}</td>
                      <td>{c.cie2}</td>
                      <td>{c.see}</td>
                      <td>
                        <strong>{c.total}</strong>
                      </td>
                      <td>{c.percentage}</td>
                      <td>{c.grade}</td>
                      <td>
                        <Badge ok={c.status === "PASS"}>{c.status}</Badge>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </section>
      ))}
    </>
  );
}

export function Attendance({ data }) {
  return (
    <div className="grid">
      {data.map((a) => (
        <article key={a.code} className="card">
          <div className="row">
            <div>
              <strong>{a.name}</strong>
              <div className="muted small">{a.code}</div>
            </div>
            <Badge ok={!a.shortage}>{a.shortage ? "Shortage" : "OK"}</Badge>
          </div>
          <div
            className="bar"
            role="progressbar"
            aria-label={`${a.code} attendance`}
            aria-valuenow={a.percentage}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <div className={`fill ${a.shortage ? "bad" : ""}`} style={{ width: `${a.percentage}%` }} />
          </div>
          <div className="row muted small">
            <span>
              {a.attended}/{a.total} classes
            </span>
            <span>{a.percentage}%</span>
          </div>
        </article>
      ))}
    </div>
  );
}

export function Notices({ data }) {
  return (
    <div className="stack">
      {data.map((n) => (
        <article key={n.id} className="card">
          <div className="row">
            <span className={`tag ${n.category}`}>{n.category}</span>
            <time className="muted small" dateTime={n.posted_on}>
              {n.posted_on}
            </time>
          </div>
          <h2>{n.title}</h2>
          <p>{n.body}</p>
        </article>
      ))}
    </div>
  );
}

function TimetableTable({ title, rows, dayLabel }) {
  return (
    <section className="card">
      <h2>{title}</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>{dayLabel}</th>
              <th>Time</th>
              <th>Course</th>
              <th>Room</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((t, i) => (
              <tr key={i}>
                <td>{t.day}</td>
                <td>
                  {t.start_time}–{t.end_time}
                </td>
                <td>
                  <strong>{t.course_code}</strong>
                  <div className="muted small">{t.course_name}</div>
                </td>
                <td>{t.room}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function Timetable({ data }) {
  return (
    <>
      <TimetableTable title="Class timetable" dayLabel="Day" rows={data.filter((t) => t.kind === "class")} />
      <TimetableTable title="Exam timetable (SEE)" dayLabel="Date" rows={data.filter((t) => t.kind === "exam")} />
    </>
  );
}
