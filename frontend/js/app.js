const API = window.SMS_CONFIG.API_BASE_URL;
let token = localStorage.getItem("sms_token");
let me = null;
let activePage = "dashboard";
let chatTimer = null;

const $ = (s) => document.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function api(path, options={}) {
  const headers = {"Content-Type":"application/json", ...(options.headers||{})};
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API}${path}`, {...options, headers});
  const data = res.status === 204 ? null : await res.json().catch(()=>({error:"Unexpected server response"}));
  if (!res.ok) throw new Error(data?.error || `Request failed (${res.status})`);
  return data;
}
function notice(message, type="success") {
  const el=$("#notice"); el.className=`alert alert-${type}`; el.textContent=message;
  el.classList.remove("d-none");
  setTimeout(()=>el.classList.add("d-none"),4500);
}
function showLogin() { $("#loginView").classList.remove("d-none"); $("#appView").classList.add("d-none"); }
function showApp() {
  $("#loginView").classList.add("d-none"); $("#appView").classList.remove("d-none");
  $("#userName").textContent=me.name; $("#userRole").textContent=me.role; $("#avatar").textContent=me.name[0].toUpperCase();
  document.querySelectorAll(".admin-only").forEach(el=>el.classList.toggle("d-none",me.role!=="admin"));
  navigate("dashboard");
}
$("#loginForm").addEventListener("submit", async e=>{
  e.preventDefault(); $("#loginError").classList.add("d-none");
  try {
    const d=await api("/auth/login",{method:"POST",body:JSON.stringify({email:$("#email").value,password:$("#password").value})});
    token=d.access_token; me=d.user; localStorage.setItem("sms_token",token); showApp();
  } catch(err) { $("#loginError").textContent=err.message; $("#loginError").classList.remove("d-none"); }
});
$("#logoutBtn").addEventListener("click",()=>{localStorage.removeItem("sms_token");token=null;me=null;showLogin();});
document.querySelectorAll(".nav-link[data-page]").forEach(b=>b.addEventListener("click",()=>navigate(b.dataset.page)));

async function navigate(page) {
  activePage=page; if(chatTimer) clearInterval(chatTimer);
  document.querySelectorAll(".nav-link[data-page]").forEach(b=>b.classList.toggle("active",b.dataset.page===page));
  $("#pageTitle").textContent=page.charAt(0).toUpperCase()+page.slice(1);
  const target=$("#pageContent"); target.innerHTML='<div class="panel">Loading…</div>';
  try {
    const renderers={dashboard:renderDashboard,students:renderStudents,teachers:renderTeachers,courses:renderCourses,
      attendance:renderAttendance,marks:renderMarks,fees:renderFees,chat:renderChat,
      notifications:renderNotifications,users:renderUsers};
    await (renderers[page]||renderDashboard)();
  } catch(e){target.innerHTML=`<div class="alert alert-danger">${esc(e.message)}</div>`;}
}
function stats(items){return `<div class="row g-3 mb-4">${items.map(x=>`<div class="col-6 col-xl-3"><div class="stat-card"><span class="stat-icon"><i class="fa-solid ${x.icon}"></i></span><div class="label">${x.label}</div><div class="value">${x.value}</div></div></div>`).join("")}</div>`}
async function renderDashboard(){
  const d=await api("/dashboard");
  if(d.role==="student"){
    $("#pageContent").innerHTML=stats([{label:"Attendance records",value:d.attendance_records,icon:"fa-calendar-check"},{label:"Attendance",value:d.attendance_percentage+"%",icon:"fa-chart-pie"},{label:"Marks records",value:d.marks.length,icon:"fa-award"},{label:"Fee records",value:d.fees.length,icon:"fa-wallet"}])+
      `<div class="panel"><h5>My academic overview</h5><p>Welcome, ${esc(me.name)}. Your attendance, marks and fee records are available in the navigation.</p></div>`;
  } else if(d.role==="teacher"){
    $("#pageContent").innerHTML=stats([{label:"Students",value:d.students,icon:"fa-users"},{label:"My subjects",value:d.subjects,icon:"fa-book"}])+
      `<div class="panel"><h5>Teacher workspace</h5><p>Use Attendance and Marks to maintain academic records. Contact an administrator if your subject assignment is missing.</p></div>`;
  } else {
    $("#pageContent").innerHTML=stats([{label:"Students",value:d.students,icon:"fa-users"},{label:"Teachers",value:d.teachers,icon:"fa-chalkboard-user"},{label:"Courses",value:d.courses,icon:"fa-book"},{label:"Attendance records",value:d.attendance_records,icon:"fa-calendar-check"}])+
      `<div class="panel"><h5>Administration overview</h5><p>Manage student records, staff, courses, attendance, marks, fees and campus announcements from the sidebar.</p><div class="mt-3"><a class="btn btn-outline-primary btn-sm" href="${API}/reports/students.csv" onclick="return downloadReport(event)">Download student CSV report</a></div></div>`;
  }
}
async function downloadReport(e){e.preventDefault();try{const r=await fetch(`${API}/reports/students.csv`,{headers:{Authorization:`Bearer ${token}`}});if(!r.ok)throw Error("Could not download report");const blob=await r.blob();const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="students.csv";a.click();URL.revokeObjectURL(a.href);}catch(err){notice(err.message,"danger")}return false}
function table(headers, rows){return `<div class="table-responsive"><table class="table"><thead><tr>${headers.map(h=>`<th>${h}</th>`).join("")}</tr></thead><tbody>${rows||""}</tbody></table></div>`}
async function renderStudents(){
  const list=await api("/students");
  $("#pageContent").innerHTML=`<div class="section-heading"><h5>Student directory</h5>${me.role==="admin"?'<button class="btn btn-primary btn-sm" onclick="studentForm()">+ Add student</button>':""}</div>
  <div class="panel"><input id="studentSearch" class="form-control mb-3" placeholder="Search by name, roll number or email">
  <div id="studentTable">${studentTable(list)}</div></div>`;
  $("#studentSearch").addEventListener("input",async e=>{const q=e.target.value.toLowerCase();$("#studentTable").innerHTML=studentTable(list.filter(s=>[s.name,s.roll_no,s.email].join(" ").toLowerCase().includes(q)))});
}
function studentTable(list){return table(["Roll No.","Student","Email","Course","Semester","Phone","Actions"],list.map(s=>`<tr><td><span class="badge-soft">${esc(s.roll_no)}</span></td><td>${esc(s.name)}</td><td>${esc(s.email)}</td><td>${esc(s.course)}</td><td>${esc(s.semester)}</td><td>${esc(s.phone)}</td><td>${me.role==="admin"?`<button class="btn btn-sm btn-outline-danger" onclick="deleteStudent(${s.id})">Delete</button>`:"—"}</td></tr>`).join(""))}
async function studentForm(){
  const courses=await api("/courses");
  const html=`<div class="panel"><h5>Add student</h5><form id="studentForm" class="row g-3">
  ${field("Full name","name")}${field("Email","email","email")}${field("Temporary password","password","password")}
  ${field("University roll number","roll_no")}${field("Phone","phone")}${field("Date of birth","dob","date")}
  <div class="col-md-4"><label class="form-label">Course</label><select name="course_id" class="form-select"><option value="">Select course</option>${courses.map(c=>`<option value="${c.id}">${esc(c.name)}</option>`)}</select></div>
  ${field("Semester","semester")}${field("Admission date","admission_date","date")}
  <div class="col-12"><label class="form-label">Address</label><textarea class="form-control" name="address"></textarea></div>
  <div class="col-12"><button class="btn btn-primary">Save student</button></div></form></div>`;
  $("#pageContent").insertAdjacentHTML("afterbegin",html);
  $("#studentForm").onsubmit=async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(e.target));try{await api("/students",{method:"POST",body:JSON.stringify(d)});notice("Student created");navigate("students")}catch(err){notice(err.message,"danger")}};
}
function field(label,name,type="text"){return `<div class="col-md-4"><label class="form-label">${label}</label><input class="form-control" name="${name}" type="${type}" ${["name","email","password","roll_no"].includes(name)?"required":""}></div>`}
async function deleteStudent(id){if(!confirm("Delete this student account and profile?"))return;try{await api(`/students/${id}`,{method:"DELETE"});notice("Student deleted");renderStudents()}catch(e){notice(e.message,"danger")}}
async function renderTeachers(){const d=await api("/teachers");$("#pageContent").innerHTML=`<div class="section-heading"><h5>Teacher directory</h5></div><div class="panel">${table(["Name","Email","Phone","Department","Qualification"],d.map(t=>`<tr><td>${esc(t.name)}</td><td>${esc(t.email)}</td><td>${esc(t.phone)}</td><td>${esc(t.department)}</td><td>${esc(t.qualification)}</td></tr>`).join(""))}</div>`}
async function renderCourses(){
 const [courses,subjects]=await Promise.all([api("/courses"),api("/subjects")]);
 $("#pageContent").innerHTML=`<div class="row g-3"><div class="col-lg-6"><div class="panel"><h5>Courses</h5>${me.role==="admin"?`<form id="courseForm" class="row g-2 mb-3"><div class="col"><input class="form-control" name="name" placeholder="Course name" required></div><div class="col"><input class="form-control" name="code" placeholder="Code"></div><div class="col-auto"><button class="btn btn-primary">Add</button></div></form>`:""}${table(["Name","Code","Duration"],courses.map(c=>`<tr><td>${esc(c.name)}</td><td>${esc(c.code)}</td><td>${esc(c.duration)}</td></tr>`).join(""))}</div></div><div class="col-lg-6"><div class="panel"><h5>Subjects</h5>
 <div class="panel mb-3">
  <form id="subjectForm" class=" g-2 mb-3">
    <div class="col">
      <input class="form-control" name="name" placeholder="Subject name" required>
    </div>
    <div class="col">
      <input class="form-control" name="code" placeholder="Subject code">
    </div>
    <div class="col">
      <select class="form-control" name="course_id" required>
        <option value="">Select course</option>
        ${courses.map(c=>`<option value="${c.id}">${c.name}</option>`).join("")}
      </select>
    </div>
    <div class="col">
      <input class="form-control" name="semester" placeholder="Semester">
    </div>
    <button class="btn btn-primary" type="submit">Add Subject</button>
  </form>
</div>
 ${table(["Subject","Course","Semester"],subjects.map(s=>`<tr><td>${esc(s.name)}</td><td>${esc(s.course)}</td><td>${esc(s.semester)}</td></tr>`).join(""))}</div></div></div>`;
 if($("#courseForm"))$("#courseForm").onsubmit=async e=>{e.preventDefault();try{await api("/courses",{method:"POST",body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});notice("Course added");renderCourses()}catch(x){notice(x.message,"danger")}};

if($("#subjectForm"))$("#subjectForm").onsubmit=async e=>{
  e.preventDefault();
  try{
    await api("/subjects",{method:"POST",body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});
    notice("Subject added");
    renderCourses();
  }catch(x){notice(x.message,"danger")}
};
}
async function renderAttendance(){
 const [a,students,subjects]=await Promise.all([api("/attendance"),api("/students"),api("/subjects")]);
 $("#pageContent").innerHTML=`<div class="panel"><h5>Attendance records</h5>${["admin","teacher"].includes(me.role)?`<form id="attForm" class="row g-2 mb-3"><div class="col-md-3"><select class="form-select" name="student_id" required><option value="">Student</option>${students.map(s=>`<option value="${s.id}">${esc(s.roll_no)} - ${esc(s.name)}</option>`)}</select></div><div class="col-md-3"><select class="form-select" name="subject_id"><option value="">Subject (optional)</option>${subjects.map(s=>`<option value="${s.id}">${esc(s.name)}</option>`)}</select></div><div class="col-md-2"><input class="form-control" type="date" name="date" required value="${new Date().toISOString().slice(0,10)}"></div><div class="col-md-2"><select class="form-select" name="status"><option>Present</option><option>Absent</option></select></div><div class="col-md-2"><button class="btn btn-primary w-100">Mark</button></div></form>`:""}${table(["Date","Student","Roll No.","Subject","Status"],a.map(x=>`<tr><td>${esc(x.date)}</td><td>${esc(x.student)}</td><td>${esc(x.roll_no)}</td><td>${esc(x.subject)}</td><td><span class="badge ${x.status==="Present"?"text-bg-success":"text-bg-danger"}">${esc(x.status)}</span></td></tr>`).join(""))}</div>`;
 if($("#attForm"))$("#attForm").onsubmit=async e=>{e.preventDefault();try{await api("/attendance",{method:"POST",body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});notice("Attendance saved");renderAttendance()}catch(x){notice(x.message,"danger")}};
}
async function renderMarks(){
 const [marks,students,subjects]=await Promise.all([api("/marks"),api("/students"),api("/subjects")]);
 $("#pageContent").innerHTML=`<div class="panel"><h5>Examination marks</h5>${["admin","teacher"].includes(me.role)?`<form id="markForm" class="row g-2 mb-3"><div class="col-md-3"><select class="form-select" name="student_id" required><option value="">Student</option>${students.map(s=>`<option value="${s.id}">${esc(s.roll_no)} - ${esc(s.name)}</option>`)}</select></div><div class="col-md-3"><select class="form-select" name="subject_id"><option value="">Subject</option>${subjects.map(s=>`<option value="${s.id}">${esc(s.name)}</option>`)}</select></div><div class="col"><input class="form-control" name="obtained" type="number" min="0" placeholder="Obtained" required></div><div class="col"><input class="form-control" name="maximum" type="number" min="1" value="100" required></div><div class="col-auto"><button class="btn btn-primary">Save</button></div></form>`:""}${table(["Student","Roll No.","Subject","Obtained","Maximum","Percentage"],marks.map(m=>`<tr><td>${esc(m.student)}</td><td>${esc(m.roll_no)}</td><td>${esc(m.subject)}</td><td>${m.obtained}</td><td>${m.maximum}</td><td>${m.percentage}%</td></tr>`).join(""))}</div>`;
 if($("#markForm"))$("#markForm").onsubmit=async e=>{e.preventDefault();try{await api("/marks",{method:"POST",body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});notice("Marks saved");renderMarks()}catch(x){notice(x.message,"danger")}};
}
async function renderFees(){
 const [fees,students]=await Promise.all([api("/fees"),api("/students")]);
 $("#pageContent").innerHTML=`<div class="panel"><h5>Fee management</h5>${me.role==="admin"?`<form id="feeForm" class="row g-2 mb-3"><div class="col-md-3"><select class="form-select" name="student_id" required><option value="">Student</option>${students.map(s=>`<option value="${s.id}">${esc(s.roll_no)} - ${esc(s.name)}</option>`)}</select></div><div class="col"><input class="form-control" name="title" placeholder="Fee title" required></div><div class="col"><input class="form-control" name="amount" type="number" min="0" placeholder="Amount" required></div><div class="col"><input class="form-control" name="due_date" type="date"></div><div class="col-auto"><button class="btn btn-primary">Add fee</button></div></form>`:""}${table(["Student","Roll No.","Fee","Amount","Due date","Status","Action"],fees.map(f=>`<tr><td>${esc(f.student)}</td><td>${esc(f.roll_no)}</td><td>${esc(f.title)}</td><td>₹${f.amount}</td><td>${esc(f.due_date)}</td><td>${esc(f.status)}</td><td>${me.role==="admin"?`<button class="btn btn-sm btn-outline-success" onclick="payFee(${f.id})">Mark paid</button>`:"—"}</td></tr>`).join(""))}</div>`;
 if($("#feeForm"))$("#feeForm").onsubmit=async e=>{e.preventDefault();try{await api("/fees",{method:"POST",body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});notice("Fee record added");renderFees()}catch(x){notice(x.message,"danger")}};
}
async function payFee(id){try{await api(`/fees/${id}`,{method:"PATCH",body:JSON.stringify({status:"Paid"})});notice("Fee marked paid");renderFees()}catch(e){notice(e.message,"danger")}}
async function renderNotifications(){
 const items=await api("/notifications");
 $("#pageContent").innerHTML=`${["admin","teacher"].includes(me.role)?`<div class="panel"><h5>Publish announcement</h5><form id="notifyForm" class="row g-2"><div class="col-md-4"><input class="form-control" name="title" placeholder="Announcement title" required></div><div class="col-md-5"><input class="form-control" name="body" placeholder="Message" required></div><div class="col-md-2"><select class="form-select" name="audience"><option value="all">Everyone</option><option value="student">Students</option><option value="teacher">Teachers</option></select></div><div class="col-md-1"><button class="btn btn-primary">Post</button></div></form></div>`:""}<div class="panel"><h5>Announcements</h5>${items.map(n=>`<div class="border-bottom py-3"><div class="d-flex justify-content-between"><strong>${esc(n.title)}</strong><small class="text-secondary">${new Date(n.created_at).toLocaleString()}</small></div><p class="mb-0 mt-2">${esc(n.body)}</p></div>`).join("")||"No notifications yet."}</div>`;
 if($("#notifyForm"))$("#notifyForm").onsubmit=async e=>{e.preventDefault();try{await api("/notifications",{method:"POST",body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});notice("Announcement published");renderNotifications()}catch(x){notice(x.message,"danger")}};
}
async function renderUsers(){
 const users=await api("/users");
 $("#pageContent").innerHTML=`<div class="panel"><h5>Create teacher or student login</h5><form id="userForm" class="row g-2 mb-4"><div class="col-md-3"><input class="form-control" name="name" placeholder="Full name" required></div><div class="col-md-3"><input class="form-control" type="email" name="email" placeholder="Email" required></div><div class="col-md-2"><input class="form-control" type="password" name="password" placeholder="Password (10+ chars)" required></div><div class="col-md-2"><select class="form-select" name="role"><option value="student">Student</option><option value="teacher">Teacher</option></select></div><div class="col-md-2"><input class="form-control" name="roll_no" placeholder="Student roll no."></div>
 <div class="col-md-2"><input class="form-control" name="phone" placeholder="Teacher phone"></div>
<div class="col-md-2"><input class="form-control" name="department" placeholder="Department"></div>
<div class="col-md-2"><input class="form-control" name="qualification" placeholder="Qualification"></div>
 <div class="col-12"><button class="btn btn-primary">Create account</button></div></form>${table(["Name","Email","Role","Status"],users.map(u=>`<tr><td>${esc(u.name)}</td><td>${esc(u.email)}</td><td>${esc(u.role)}</td><td>${u.active?"Active":"Disabled"}</td></tr>`).join(""))}</div>`;
 $("#userForm").onsubmit=async e=>{e.preventDefault();try{await api("/users",{method:"POST",body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});notice("Account created");renderUsers()}catch(x){notice(x.message,"danger")}};
}
async function renderChat(){
 const users=await api("/users");
 const choices=users.filter(u=>u.id!==me.id);
 $("#pageContent").innerHTML=`<div class="panel"><h5>Messages</h5><div class="row g-3"><div class="col-md-4"><label class="form-label">Choose a person</label><select id="chatPerson" class="form-select"><option value="">Select user</option>${choices.map(u=>`<option value="${u.id}">${esc(u.name)} (${esc(u.role)})</option>`).join("")}</select></div><div class="col-md-8"><div id="chatMessages" class="chat-box">Choose a person to view messages.</div><form id="chatForm" class="d-flex gap-2 mt-2"><input id="chatText" class="form-control" placeholder="Write a message…" maxlength="4000" required><button class="btn btn-primary">Send</button></form></div></div></div>`;
 const load=async()=>{const id=$("#chatPerson").value;if(!id)return;const msgs=await api(`/messages/${id}`);$("#chatMessages").innerHTML=msgs.map(m=>`<div class="chat-message ${m.sender_id===me.id?"mine":""}"><div>${esc(m.body)}</div><small>${esc(m.sender)} · ${new Date(m.sent_at).toLocaleString()}</small></div>`).join("")||"No messages yet.";$("#chatMessages").scrollTop=$("#chatMessages").scrollHeight};
 $("#chatPerson").onchange=()=>{load();if(chatTimer)clearInterval(chatTimer);chatTimer=setInterval(load,5000)};
 $("#chatForm").onsubmit=async e=>{e.preventDefault();if(!$("#chatPerson").value)return notice("Select a recipient","warning");try{await api("/messages",{method:"POST",body:JSON.stringify({recipient_id:$("#chatPerson").value,body:$("#chatText").value})});$("#chatText").value="";load()}catch(x){notice(x.message,"danger")}};
}
(async function init(){if(!token)return showLogin();try{me=await api("/auth/me");showApp()}catch(e){localStorage.removeItem("sms_token");token=null;showLogin()}})();
