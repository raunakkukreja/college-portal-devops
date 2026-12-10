import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { Attendance, Marks } from "./views";

const marksData = {
  student: { usn: "1RV22CS001", name: "Aarav Sharma" },
  courses: [
    { code: "CS401", name: "Algorithms", semester: 4, credits: 4, cie1: 24, cie2: 23, see: 46, total: 93,
      max_total: 100, percentage: 93, grade: "O", grade_point: 10, status: "PASS" },
    { code: "CS402", name: "Operating Systems", semester: 4, credits: 4, cie1: 8, cie2: 10, see: 12, total: 30,
      max_total: 100, percentage: 30, grade: "F", grade_point: 0, status: "FAIL" },
  ],
  summary: { sgpa: [{ semester: 4, sgpa: 5 }], cgpa: 7.25, percentage: 61.5, credits_earned: 4, backlogs: 1 },
};

/** Stub fetch with { "/path": [status, body] }. */
function mockFetch(routes) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url) => {
      const [status, body] = routes[Object.keys(routes).find((p) => url.endsWith(p))];
      return { ok: status < 400, status, json: async () => body };
    }),
  );
}

beforeEach(() => localStorage.clear());
afterEach(() => vi.unstubAllGlobals());

function signIn(password = "Student@123") {
  fireEvent.change(screen.getByLabelText(/usn/i), { target: { value: "1RV22CS001" } });
  fireEvent.change(screen.getByLabelText(/password/i), { target: { value: password } });
  fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
}

describe("login flow", () => {
  it("logs in, stores the session and shows marks with the bearer token", async () => {
    mockFetch({
      "/auth/login": [200, { access_token: "a.b.c", student: marksData.student }],
      "/marks": [200, marksData],
    });
    render(<App />);
    signIn();

    expect(await screen.findByText(/Aarav Sharma/)).toBeInTheDocument();
    expect(await screen.findByText("CS401")).toBeInTheDocument();
    expect(fetch).toHaveBeenLastCalledWith(
      expect.stringMatching(/\/marks$/),
      expect.objectContaining({ headers: expect.objectContaining({ Authorization: "Bearer a.b.c" }) }),
    );
    expect(JSON.parse(localStorage.getItem("portal.session")).token).toBe("a.b.c");
  });

  it("shows the server error on wrong password", async () => {
    mockFetch({ "/auth/login": [401, { detail: "Invalid USN or password" }] });
    render(<App />);
    signIn("nope");
    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid USN or password");
  });

  it("returns to login when the token is rejected", async () => {
    localStorage.setItem("portal.session", JSON.stringify({ token: "expired", student: marksData.student }));
    mockFetch({ "/marks": [401, { detail: "Not authenticated" }] });
    render(<App />);
    expect(await screen.findByRole("button", { name: /sign in/i })).toBeInTheDocument();
  });
});

describe("views", () => {
  it("Marks shows CIE/SEE breakdown, GPA summary and pass/fail", () => {
    render(<Marks data={marksData} />);
    expect(screen.getByText("7.25")).toBeInTheDocument(); // CGPA
    expect(screen.getByText("5.00")).toBeInTheDocument(); // SGPA
    const row = screen.getByText("CS401").closest("tr");
    expect([...row.cells].map((td) => td.textContent).slice(1, 8)).toEqual(["4", "24", "23", "46", "93", "93", "O"]);
    expect(screen.getByText("PASS")).toBeInTheDocument();
    expect(screen.getByText("FAIL")).toBeInTheDocument();
  });

  it("Attendance flags courses below 75%", () => {
    render(
      <Attendance
        data={[
          { code: "CS401", name: "Algorithms", attended: 40, total: 44, percentage: 90.91, shortage: false },
          { code: "CS403", name: "DBMS", attended: 29, total: 40, percentage: 72.5, shortage: true },
        ]}
      />,
    );
    expect(screen.getAllByText("Shortage")).toHaveLength(1);
    expect(screen.getByRole("progressbar", { name: "CS403 attendance" })).toHaveAttribute("aria-valuenow", "72.5");
  });
});
