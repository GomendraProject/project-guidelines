// Sample project report in APA 7 student-paper format. Content is fictional; references are real.
const A = require('./apa');
const { D, p, pFlush, center, blank, h1, h2, h3, h4, h5, quote, bullets, numbered, table, figure, code, ref, sp, runs } = A;

const TITLE = 'LabSlot: A Web-Based Booking System for Shared Computer Laboratories in an Undergraduate College';
// Chapters: numbered, each on a new page; Level 2 and 3 headings numbered within the chapter (department rule).
let ch = 0, s2 = 0, s3 = 0;
const chapter = (t) => { ch++; s2 = 0; return h1(`Chapter ${ch}: ${t}`, { pageBreakBefore: true }); };
const H2 = (t) => { s2++; s3 = 0; return h2(`${ch}.${s2} ${t}`); };
const H3 = (t) => { s3++; return h3(`${ch}.${s2}.${s3} ${t}`); };

const c = [];
const add = (...xs) => xs.flat().forEach((x) => c.push(x));

// ---------- Title page (student version) ----------
add(blank(), blank(), blank());
add(new D.Paragraph({ ...sp(), alignment: D.AlignmentType.CENTER, children: [new D.TextRun({ text: TITLE, bold: true }), new D.FootnoteReferenceRun(1)] }));
add(blank());
add(center('Asha Shrestha'));
add(center('Department of Computer Applications, Example University'));
add(center('CAP 499: Project Work'));
add(center('Sarita Gurung'));
add(center('July 10, 2026'));

// ---------- Abstract ----------
add(h1('Abstract', { pageBreakBefore: true }));
add(pFlush('Students at many colleges reserve shared computer laboratory machines through a paper register kept at the laboratory door. The register cannot be checked remotely, it allows the same machine to be promised twice, and it gives administrators no record of how the laboratories are used. This project designed, built, and evaluated LabSlot, a web-based booking system that lets students view free machines, book and cancel time slots, and receive confirmation by email, while laboratory assistants check students in and block machines for maintenance. The system was developed in three iterations with the Django framework and a PostgreSQL database. A transaction that locks the selected machine before a booking is saved prevents double booking, and a scheduled job releases slots when students do not arrive. Requirements were gathered through a questionnaire answered by 64 students and interviews with six laboratory staff. Testing comprised 48 unit tests, 12 integration tests, and 30 system test cases, all of which passed in the final build. In a usability study with 12 participants, the mean System Usability Scale score was 78.5 (*SD* = 8.2), above the commonly cited average of 68. No double bookings occurred during a load test with 50 simultaneous users. The results suggest that a small, well-scoped web application can replace a paper register and give staff usable data on laboratory demand.'));
add(new D.Paragraph({ ...sp(), indent: { firstLine: A.IND }, children: [new D.TextRun({ text: 'Keywords:', italics: true }), new D.TextRun(' resource booking, web application, Django, concurrency control, usability evaluation')] }));

// ---------- Table of contents (not required by APA for student papers; added for a long report) ----------
add(new D.Paragraph({ ...sp(), pageBreakBefore: true, alignment: D.AlignmentType.CENTER, children: [new D.TextRun({ text: 'Table of Contents', bold: true })] }));
add(new D.TableOfContents('Table of Contents', { hyperlink: true, headingStyleRange: '1-2' }));

// ---------- Text: numbered chapters (department rule), each on a new page ----------
add(chapter('Introduction'));
add(p('The computer laboratory is one of the most heavily used shared resources in an undergraduate computing program. Students need machines with specific software for practical classes, assignments, and project work, and demand rises sharply before submission deadlines and examinations. At Example University, the Department of Computer Applications runs three laboratories with 90 machines in total, used by about 600 students across four year groups. Outside scheduled classes, machines are allocated on a first-come, first-served basis through a paper register kept at the door of each laboratory.'));
add(p('This report describes the analysis, design, implementation, and evaluation of LabSlot, a web application that replaces the paper register with online booking. This chapter sets out the background, the problem, the objectives, and the scope of the project. Chapter 2 reviews related literature and Chapter 3 explains the development methodology. Chapters 4 and 5 present the analysis and design of the system, and Chapter 6 describes its implementation. Chapter 7 reports the results of testing and evaluation, Chapter 8 discusses them, and Chapter 9 concludes with what the project achieved and what remains to be done.'));

add(H2('Background'));
add(p('Under the current process, a student who wants a machine for a free period must walk to the laboratory, find the register, and write their name against a machine and a time. The laboratory assistant on duty checks the register when students arrive and settles disputes. The register is replaced every week and old pages are filed, so the department has no easy way to see how often each laboratory is used or at which times demand exceeds supply. According to the laboratory in-charge, disputes over double-booked machines occur "almost every day in the week before project submission" (B. Thapa, personal communication, March 4, 2026).'));
add(p('Web-based booking is now common for resources such as meeting rooms, sports facilities, and medical appointments, and the department already gives every student a university email account and Wi-Fi access. A booking system that students can reach from their phones would therefore require no new infrastructure beyond a server, which the department\'s IT unit agreed to provide.'));

add(H2('Problem Statement'));
add(p('The paper register causes four problems. First, students cannot see availability without being physically present, so they often walk to a laboratory only to find it full. Second, nothing prevents two students from being promised the same machine, because names are sometimes written in pencil, crossed out, or added in the margin. Third, booked machines stay idle when students do not arrive, because the assistant has no reliable way to know that a booking has lapsed. Fourth, the department lacks usage data with which to plan opening hours and justify new equipment. In the requirements questionnaire described later in this report, 41 of 64 students (64%) said they had arrived at a laboratory and found no free machine at least once in the previous month.'));

add(H2('Objectives'));
add(p('The main objective of the project was to develop a web-based system that allows students to book shared laboratory machines in advance and that gives staff accurate, real-time control of laboratory use. The specific objectives were to:'));
add(numbered([
  'identify the booking needs of students and laboratory staff through a questionnaire and interviews;',
  'design and implement a booking system that shows availability in real time and makes double booking impossible;',
  'provide check-in, maintenance blocking, and automatic release of unused slots for laboratory assistants;',
  'produce usage reports that help administrators plan laboratory hours; and',
  'evaluate the system for correctness, performance, and usability.',
]));

add(H2('Scope and Limitations'));
add(p('LabSlot covers the three laboratories of the Department of Computer Applications and supports three roles: student, laboratory assistant, and administrator. It handles bookings for individual machines in fixed one-hour slots during laboratory opening hours (8:00 a.m. to 6:00 p.m., Sunday to Friday). Timetabled classes are entered by the administrator as whole-laboratory blocks.'));
add(p('The project has several limitations. It does not integrate with the university\'s student information system, so student accounts are created through self-registration restricted to the university email domain. It does not manage software installed on each machine, printing, or equipment loans. The evaluation was carried out in a test deployment over 2 weeks rather than in full production, and the usability study involved 12 participants, which is enough to reveal most usability problems (Nielsen & Landauer, 1993) but not to support statistical generalization.'));

// ---------- Literature review ----------
add(chapter('Literature Review'));
add(p('This chapter reviews literature in four areas that shaped the project: software development process models, the architecture of web applications, data modeling and concurrency, and the evaluation of usability and user acceptance. It ends by identifying the gap that LabSlot addresses.'));

add(H2('Software Development Process Models'));
add(p('Sommerville (2016) distinguished plan-driven processes, in which all activities are planned in advance and progress is measured against the plan, from incremental processes, in which the system is built and delivered in a series of versions that each add functionality. Plan-driven development suits systems whose requirements are stable and well understood, whereas incremental development lowers the cost of changing requirements and gives users working software early. Boehm (1988) proposed the spiral model, which organizes development as a series of cycles, each beginning with the identification and resolution of the main risks. Pressman and Maxim (2020) noted that most contemporary student and small-team projects use an iterative, incremental approach because requirements are discovered and refined as users see early versions.'));
add(p('For LabSlot, the riskiest part of the system was the booking engine, which must remain correct when many students try to book at once. An incremental process allowed this component to be built and tested in a dedicated iteration after the simpler account and laboratory-management features were stable.'));

add(H2('Web Application Architecture'));
add(p('Fielding (2000) defined Representational State Transfer as an architectural style for distributed hypermedia systems built on a client-server separation, stateless interaction, and a uniform interface. Although LabSlot renders pages on the server rather than exposing a public application programming interface, its URL design follows Representational State Transfer principles: each laboratory, machine, and booking is a resource with its own address, and state-changing operations use HTTP POST requests rather than links.'));
add(p('The model-view-controller (MVC) pattern separates the data and rules of an application (the model) from its presentation (the view) and from the code that interprets user input (the controller; Krasner & Pope, 1988). Fowler (2002) described how layered enterprise applications separate presentation, domain logic, and data source, and how a service layer can collect the business rules that would otherwise be scattered across controllers. Django follows a variant of MVC in which "views" play the role of controllers and "templates" render the presentation (Django Software Foundation, 2025). LabSlot adds a service layer for booking rules, following Fowler\'s recommendation, so that the same rules apply whether a booking is created by a student, an assistant, or an automated job.'));

add(H2('Data Modeling and Concurrency Control'));
add(p('Codd (1970) introduced the relational model, in which data are represented as relations and accessed through declarative queries rather than by navigating pointers. Chen (1976) proposed the entity-relationship (ER) model as a way to describe the entities in a domain and the relationships among them before choosing a physical database design. The ER model remains the standard tool for database design in software engineering textbooks (Sommerville, 2016) and was used to design the LabSlot database.'));
add(p('A booking system must also handle concurrent updates. If two students request the same machine and slot at the same moment, both requests may read the machine as free before either writes a booking. Relational database systems prevent such race conditions through transactions, locks, and integrity constraints. PostgreSQL supports row-level locking with the `SELECT ... FOR UPDATE` statement and unique constraints that reject a second identical row (PostgreSQL Global Development Group, 2024). LabSlot combines both mechanisms, as described in Chapter 5.'));

add(H2('Usability, Accessibility, and User Acceptance'));
add(p('Davis (1989) proposed the technology acceptance model, which holds that people\'s intention to use a system depends mainly on its perceived usefulness and perceived ease of use. A booking system that is harder to use than writing a name in a register is unlikely to be adopted, however useful it is in principle. Ease of use was therefore treated as a primary requirement rather than a later refinement.'));
add(p('The System Usability Scale (SUS) is a 10-item questionnaire that yields a single score from 0 to 100 (Brooke, 1996). It is quick to administer and has been validated in many studies. Bangor et al. (2008) analyzed nearly 3,500 SUS surveys and found the scale reliable across interface types, and Lewis (2018) reviewed later research and confirmed that a score of 68 represents roughly average usability. On the question of sample size, Nielsen and Landauer (1993) modeled the discovery of usability problems and showed that a small number of test users finds most problems, with diminishing returns as more users are added. The World Wide Web Consortium (2023) Web Content Accessibility Guidelines (WCAG) 2.2 set out testable criteria for making web content accessible to people with disabilities; LabSlot targets conformance level AA.'));

add(H2('Software Quality and Security'));
add(p('The International Organization for Standardization (ISO, 2011) defined a product quality model with eight characteristics, including functional suitability, performance efficiency, usability, reliability, and security. The model gives a checklist against which non-functional requirements can be written and tested. For security, the OWASP Foundation (2021) listed the 10 most critical web application security risks, with broken access control first and injection third. Because LabSlot stores personal data and enforces role-based permissions, the OWASP list was used to guide both the design and the security tests. Myers et al. (2011) argued that the purpose of testing is to find errors rather than to show that a program works, and that test cases should cover invalid and unexpected inputs as well as valid ones; this principle shaped the test plan.'));

add(H2('Summary and Research Gap'));
add(p('The literature provides well-established methods for each part of the project: incremental development for managing risk, layered MVC architecture for separating concerns, relational modeling and transactions for correctness, and SUS and WCAG for usability and accessibility. General-purpose calendar and room-booking tools exist, but they book whole rooms rather than individual machines, do not support check-in or automatic release of unused slots, and do not restrict users to a university domain without paid licenses. No tool was available to the department that combined machine-level booking, no-show handling, and usage reporting. LabSlot was designed to fill this gap with a small, maintainable system that the department can host and modify itself.'));

// ---------- Methodology ----------
add(chapter('Methodology'));
add(H2('Development Model'));
add(p('The project followed an iterative and incremental model (Sommerville, 2016). After an initial analysis and design phase, the system was built in three iterations, each ending with a working version demonstrated to the laboratory in-charge. Iteration 1 delivered user accounts, roles, and laboratory and machine management. Iteration 2 delivered the booking engine, including availability search, booking, cancellation, and concurrency control. Iteration 3 delivered check-in, automatic release, usage reports, and improvements identified during testing.'));

add(H2('Requirements Gathering'));
add(p('Requirements were gathered in two ways. First, an online questionnaire (Appendix A) was sent to all students in the department in March 2026 and received 64 responses, a response rate of about 11%. The questionnaire asked how often students used the laboratories outside class, what problems they had experienced, and which features they would value. Second, semi-structured interviews of 20 to 30 minutes were held with the laboratory in-charge, four laboratory assistants, and the head of department. Interview notes were coded by theme and combined with the questionnaire results to produce the requirements in Chapter 4. Participation was voluntary, and no names were recorded in the questionnaire.'));

add(H2('Tools and Technologies'));
add(p('Table 1 lists the main tools and technologies used and the reason each was chosen. Python and Django were chosen because the student developer and the department\'s IT staff already knew them, which matters for maintenance after the project ends.'));
add(table({ num: 1, title: 'Tools and Technologies Used in the Project', widths: [2.2, 2.0, 4.2],
  header: ['Purpose', 'Tool', 'Reason for choice'],
  rows: [
    ['Programming language', 'Python 3.12', 'Known to the developer and IT staff'],
    ['Web framework', 'Django 5.2', 'Built-in authentication, admin site, and object-relational mapper'],
    ['Database', 'PostgreSQL 17', 'Row-level locking and reliable transactions'],
    ['User interface', 'Bootstrap 5.3', 'Responsive layout for phones'],
    ['Diagrams', 'Mermaid', 'Diagrams kept as text in the repository'],
    ['Version control', 'Git and GitHub', 'History, issues, and backup'],
    ['Testing', 'Django test framework', 'Runs unit and integration tests on a test database'],
  ] }));

add(H2('Evaluation Method'));
add(p('The system was evaluated in three ways. Functional correctness was checked through unit, integration, and system tests. Performance and concurrency were checked with a script that simulated 50 students booking at the same time. Usability was evaluated through a task-based study with 12 participants (eight students and four laboratory staff), who completed five tasks while thinking aloud and then filled in the SUS questionnaire (Brooke, 1996). Task completion, time on task, and SUS scores were recorded. Participants gave verbal consent and could stop at any time.'));
add(p('This report is formatted according to the seventh edition of the *Publication Manual of the American Psychological Association* (American Psychological Association, 2020).'));

add(H2('Use of Generative AI Tools'));
add(p('ChatGPT (OpenAI, 2026) was used during testing to suggest additional edge cases for the booking rules, such as bookings that cross midnight or are made exactly at the start of a slot. I checked each suggestion and turned only those relevant to the system into test cases. No text in this report and no code in the submitted system was generated by an AI tool. This use was disclosed to and approved by the project supervisor.'));

// ---------- System analysis ----------
add(chapter('System Analysis'));
add(p('This chapter presents the requirements derived from the questionnaire and interviews, an assessment of the project\'s feasibility, and the use case model.'));

add(H2('Questionnaire and Interview Findings'));
add(p('Of the 64 students who answered the questionnaire, 18 were in their first year, 15 in their second, 17 in their third, and 14 in their fourth. Most respondents (47, or 73%) used a laboratory outside class at least once a week. Table 2 shows the features respondents selected as most useful; each respondent could choose up to three.'));
add(table({ num: 2, title: 'Features Students Selected as Most Useful', widths: [5.0, 1.6, 1.8], align: ['l', 'c', 'c'],
  header: ['Feature', '*n*', '% of respondents'],
  rows: [
    ['See availability online', '58', '91'],
    ['Book in advance', '52', '81'],
    ['Cancel online', '31', '48'],
    ['Reminders before a booking', '27', '42'],
    ['Book a specific machine', '19', '30'],
    ['Other', '4', '6'],
  ],
  note: '*N* = 64. Percentages do not sum to 100 because respondents could select up to three features.' }));
add(p('The interviews added the staff perspective. All four laboratory assistants named disputes over double-booked machines as the most stressful part of their work, and three described booked machines left idle while other students waited. The head of department asked for data on usage by hour, to decide whether to extend opening hours during examination periods. Two themes were common to students and staff: the need to see availability without visiting the laboratory and the need to free machines that are booked but unused. These themes became requirements FR2 and FR8.'));
add(H2('Requirements Analysis'));
add(H3('Functional Requirements'));
add(p('Table 3 lists the functional requirements, grouped by role. Each requirement has an identifier that is used in the test cases in Appendix B.'));
add(table({ num: 3, title: 'Functional Requirements of LabSlot', widths: [1.0, 1.6, 5.8],
  header: ['ID', 'Role', 'Requirement'],
  rows: [
    ['FR1', 'All users', 'Register with a university email address and log in'],
    ['FR2', 'Student', 'View free machines in each laboratory for any slot in the next 7 days'],
    ['FR3', 'Student', 'Book one machine for one slot, up to two bookings per day'],
    ['FR4', 'Student', 'Cancel a booking up to 15 minutes before it starts'],
    ['FR5', 'Student', 'Receive email confirmation of bookings and cancellations'],
    ['FR6', 'Assistant', 'Check in students who arrive for a booking'],
    ['FR7', 'Assistant', 'Block a machine for maintenance for one or more days'],
    ['FR8', 'System', 'Release a booking automatically 15 minutes after its start if not checked in'],
    ['FR9', 'Administrator', 'Manage laboratories, machines, slots, and timetabled classes'],
    ['FR10', 'Administrator', 'View and export usage reports by laboratory, day, and hour'],
  ] }));

add(H3('Non-Functional Requirements'));
add(p('The non-functional requirements were organized using the ISO/IEC 25010 quality characteristics (ISO, 2011):'));
add(bullets([
  '**Performance efficiency:** pages load in under 2 seconds for 50 concurrent users on the department server.',
  '**Reliability:** no machine can be booked twice for the same slot, under any pattern of concurrent requests.',
  '**Usability:** a first-time student can book a machine without help in under 2 minutes, and the mean SUS score is at least 68.',
  '**Accessibility:** pages meet WCAG 2.2 Level AA (World Wide Web Consortium, 2023).',
  '**Security:** passwords are stored hashed, every page enforces role-based access, and the OWASP Top 10 risks are addressed (OWASP Foundation, 2021).',
  '**Maintainability:** the code follows the framework\'s conventions and has automated tests for every booking rule.',
]));

add(H2('Feasibility Study'));
add(h4('Technical Feasibility.', 'All required technologies are open source and mature, and the developer had used Python and Django in earlier courses. The department\'s IT unit provided a virtual server with 2 CPU cores and 4 GB of memory, which load testing showed to be sufficient.'));
add(h4('Economic Feasibility.', 'The system has no license costs. The only costs were the developer\'s time and a share of an existing server, so the project was economically feasible within a student project budget.'));
add(h4('Operational Feasibility.', 'Every student already has a university email account and a smartphone or laptop, and the laboratory staff who were interviewed welcomed the removal of the paper register. The main operational risk was that students would ignore the new system; this was reduced by keeping the booking flow to three steps and by having assistants direct walk-in students to book through a QR code posted at each laboratory, beside a one-page user guide (Appendix C).'));
add(h4('Schedule Feasibility.', 'The project was planned for 16 weeks, from March to June 2026, and was completed on schedule. The timeline is given in Appendix D.'));

add(H2('Use Case Model'));
add(p('Figure 1 shows the main use cases and the actors who perform them. Students view, book, and cancel; assistants check students in and block machines; administrators manage the laboratories and view reports. All actors register and log in through the same authentication use case.'));
add(figure({ num: 1, title: 'Use Case Diagram of LabSlot', file: 'usecase.png', widthIn: 3.0,
  note: 'Automatic release of unused bookings (FR8) is performed by a scheduled job and is not shown as a use case.' }));

// ---------- System design ----------
add(chapter('System Design'));
add(H2('System Architecture'));
add(p('LabSlot uses a three-tier architecture (Figure 2). The presentation tier consists of server-rendered HTML pages styled with Bootstrap. The application tier is a Django project in which views handle requests, forms validate input, and a booking service holds all booking rules. The data tier is a PostgreSQL database. A scheduled job, run every 5 minutes, releases bookings that have not been checked in. Placing the booking rules in a single service, rather than in each view, follows the service-layer pattern described by Fowler (2002) and means the scheduled job and the web pages apply identical rules.'));
add(figure({ num: 2, title: 'Three-Tier Architecture of LabSlot', file: 'architecture.png', widthIn: 2.9 }));

add(H2('Database Design'));
add(p('The database was designed with an ER model (Chen, 1976) and then mapped to relational tables (Codd, 1970). Figure 3 shows the six entities and their relationships. A laboratory contains many machines; a booking links one user, one machine, one time slot, and a date; and a maintenance block removes a machine from use on a given date. A unique constraint on the combination of machine, date, and time slot for active bookings ensures at the database level that no machine can hold two active bookings for the same slot.'));
add(figure({ num: 3, title: 'Entity-Relationship Diagram of the LabSlot Database', file: 'er.png', widthIn: 5.6,
  note: 'PK = primary key; FK = foreign key; UK = unique key. Crow\'s foot notation shows cardinality.' }));

add(H2('Booking Algorithm'));
add(p('The booking algorithm (Figure 4) checks the request in three stages. It first validates the form and the student\'s daily booking limit. It then opens a database transaction and locks the row for the selected machine, so that any other request for the same machine waits until the transaction ends. Finally, it checks that the machine is active, is not blocked for maintenance, and has no active booking for the slot, and only then inserts the booking. If the machine is no longer free, the transaction is rolled back and the student is offered the nearest free machine in the same laboratory.'));
add(figure({ num: 4, title: 'Flowchart of the Booking Algorithm', file: 'flow.png', widthIn: 3.0 }));

add(H2('Interface Design'));
add(p('Interface design began with paper sketches, which were shown to five students before any code was written. The sketches showed that students thought of availability as a grid of machines against hours, so the main page presents each laboratory as a grid in which free cells are links and booked cells are shaded and labeled. Color is never the only cue: booked cells also carry the word "Booked", to meet the WCAG requirement that information not be conveyed by color alone (World Wide Web Consortium, 2023). All pages use a single-column layout on phones.'));

add(H2('Security Design'));
add(p('Security measures were chosen by working through the OWASP Top 10 (OWASP Foundation, 2021). Table 4 summarizes the main risks and the measures taken against each.'));
add(table({ num: 4, title: 'Security Risks Addressed in the Design', widths: [3.0, 5.4],
  header: ['Risk', 'Measure in LabSlot'],
  rows: [
    ['Broken access control', 'Every view checks the user\'s role; students can cancel only their own bookings'],
    ['Cryptographic failures', 'Passwords hashed with PBKDF2; site served only over HTTPS'],
    ['Injection', 'All queries built through Django’s object-relational mapper with bound parameters'],
    ['Identification and authentication failures', 'Email verification, login rate limiting, and session expiry after 30 minutes'],
    ['Security misconfiguration', 'Debug mode off in production; secrets read from environment variables'],
  ] }));

// ---------- Implementation ----------
add(chapter('Implementation'));
add(p('This chapter describes the development environment and the implementation of the main modules. The full source code is in the project repository at https://github.com/example/labslot. Code excerpts are kept short; a longer excerpt of the booking service appears in Appendix E.'));

add(H2('Development Environment'));
add(p('Development took place on a laptop running Ubuntu 24.04, with the code in a Git repository hosted on GitHub. Each feature was developed on its own branch and merged after its tests passed. A separate settings file was used for the department server, where the application ran behind the Nginx web server.'));

add(H2('Module Implementation'));
add(H3('Accounts and Roles Module'));
add(p('The accounts module extends Django\'s built-in user model with a role field that takes one of three values: student, assistant, or administrator. Registration is restricted to addresses ending in the university\'s email domain, and an account becomes active only after the user follows a link sent by email. Role checks are implemented as a decorator applied to every view, so a view without a role check fails an automated test that scans the URL configuration.'));

add(H3('Booking Module'));
add(p('The booking module contains the availability grid, the booking and cancellation views, and the booking service. The availability grid is built with a single query that returns all active bookings and maintenance blocks for a laboratory and date, which keeps page load time constant as the number of machines grows.'));
add(h4('Concurrency Control.', 'The booking service wraps each booking in a database transaction and locks the machine row with `select_for_update()` before checking availability (see Appendix E). The unique constraint described in Section 5.2 acts as a second line of defense: even if the service logic contained an error, the database would reject a duplicate booking.'));
add(h4('Automatic Release.', 'A management command, scheduled every 5 minutes with the operating system\'s cron service, marks bookings as released if they started more than 15 minutes earlier and have not been checked in. Released slots immediately become available in the grid. Two details of this command needed particular care.'));
add(h5('Handling Clock Differences.', 'Early tests showed that bookings were released a few seconds early when the application server and database server clocks differed. The command was changed to use the database\'s own clock for all time comparisons, which removed the problem.'));
add(h5('Notifying Students.', 'When a booking is released, the student receives an email explaining why, so that a student who arrives late understands what happened. To avoid flooding inboxes, the email is sent only for the first released booking each day.'));

add(H3('Reports Module'));
add(p('The reports module gives administrators a summary of bookings, check-ins, no-shows, and cancellations by laboratory, day of week, and hour. Reports can be exported as comma-separated values for further analysis in a spreadsheet.'));

// ---------- Testing and evaluation ----------
add(chapter('Testing and Evaluation'));
add(H2('Testing Strategy'));
add(p('Testing followed the principle that tests should try to make the program fail (Myers et al., 2011). Unit tests covered each booking rule in isolation, integration tests covered complete requests through views, forms, the service, and the database, and system tests covered complete user scenarios in a browser against the requirements in Table 3. Table 5 summarizes the results of the final test run.'));
add(table({ num: 5, title: 'Summary of Test Results for the Final Build', widths: [3.0, 1.5, 1.5, 1.5, 1.5], align: ['l', 'c', 'c', 'c', 'c'],
  header: ['Test level', 'Cases', 'Passed', 'Failed', 'Pass rate'],
  rows: [
    ['Unit', '48', '48', '0', '100%'],
    ['Integration', '12', '12', '0', '100%'],
    ['System', '30', '30', '0', '100%'],
    ['Total', '90', '90', '0', '100%'],
  ],
  note: 'In the first system test run, 2 of the 30 cases failed (TC14 and TC22 in Appendix B); both defects were fixed and the cases passed on retest.' }));

add(H2('Concurrency and Performance Testing'));
add(p('A Python script started 50 threads that logged in as different students and tried to book the same machine and slot at the same moment. The test was repeated 20 times. In every run exactly one booking succeeded and 49 requests received the message that the machine was no longer free, so no double booking occurred in 1,000 attempts. In a second test, 50 simulated users browsed and booked freely for 10 minutes; the median page response time was 180 ms and the 95th percentile was 640 ms, within the 2-second requirement.'));

add(H2('Usability Evaluation'));
add(p('Twelve participants each completed five tasks: log in (T1), find a free machine for a given time (T2), book it (T3), cancel the booking (T4), and, for the four staff participants only, export a weekly usage report (T5). Students completed T1 to T4 without help, with one exception: one student booked the wrong hour in T3 because the grid header scrolled out of view on a small phone. The header was made to stay fixed at the top of the screen in Iteration 3. Three of the four staff participants completed T5 without help. Figure 5 shows the mean time taken for each task.'));
add(figure({ num: 5, title: 'Mean Completion Time for Each Usability Task', file: 'times.png', widthIn: 5.2,
  note: 'T1 to T4: *n* = 12; T5: *n* = 4 (staff participants only).' }));
add(p('SUS scores ranged from 65.0 to 92.5, with a mean of 78.5 (*SD* = 8.2). Ten of the 12 participants gave scores above 68, the average reported in earlier research (Lewis, 2018). Comments in the think-aloud sessions were mostly positive about the grid view. The most frequent request, made by five participants, was for a reminder notification shortly before a booking began. One participant summarized the change as follows:'));
add(quote('With the register I used to go down to the lab three times before I found a free computer. Now I check on my phone between classes and walk down only when I have a booking. The only thing I would add is a reminder, because twice I forgot I had booked and lost the slot. (Participant 7, think-aloud session)'));

add(H2('Evaluation Against Objectives'));
add(p('Table 6 compares the results with the objectives stated in Section 1.3.'));
add(table({ num: 6, title: 'Achievement of Project Objectives', widths: [3.6, 4.8],
  header: ['Objective', 'Evidence'],
  rows: [
    ['Identify booking needs', 'Questionnaire (*n* = 64) and six staff interviews'],
    ['Real-time booking without double booking', 'No double bookings in 1,000 concurrent attempts'],
    ['Check-in, blocking, and automatic release', 'FR6 to FR8 implemented and passed system tests'],
    ['Usage reports for planning', 'FR10 implemented; three of four staff exported a report unaided'],
    ['Evaluate correctness, performance, usability', 'All 90 tests passed; 95th percentile 640 ms; SUS *M* = 78.5'],
  ] }));

// ---------- Discussion ----------
add(chapter('Discussion'));
add(p('The results show that LabSlot met its main objectives. The most important technical result is that combining a row lock in the application with a unique constraint in the database prevented double booking under heavy concurrent load. This confirms the value of enforcing critical rules in the database as well as in application code, a practice consistent with the relational model\'s emphasis on integrity (Codd, 1970).'));
add(p('The SUS mean of 78.5 suggests that users found the system easy to use, which the technology acceptance model identifies as a key predictor of adoption (Davis, 1989). The fact that most usability problems were found by the first few participants is consistent with the model of Nielsen and Landauer (1993). However, the participants were volunteers who may have been more comfortable with technology than the average student, so the scores may overstate usability for the whole student body.'));
add(p('Several limitations should be noted. The system was evaluated in a 2-week test deployment, so long-term effects such as reduced no-show rates could not be measured. The concurrency test used a single application server; a deployment with several servers would still be protected by the database constraint but has not been tested. Finally, the questionnaire response rate of about 11% means that the requirements may not reflect the needs of students who rarely use the laboratories.'));

// ---------- Conclusion ----------
add(chapter('Conclusion and Future Work'));
add(p('This project replaced a paper laboratory register with LabSlot, a web-based booking system for individual machines. The system lets students see availability and book from any device, gives laboratory assistants tools for check-in and maintenance, releases unused slots automatically, and provides administrators with usage reports. Testing showed that the system is correct under concurrent load and performs well on modest hardware, and a usability study found it easy to use.'));
add(p('Future work should address the limitations identified above and the requests made by participants. The following extensions are recommended:'));
add(bullets([
  'email and push reminders 30 minutes before a booking starts, the feature most requested in the usability study;',
  'single sign-on with the university\'s student information system, removing the need for self-registration;',
  'a waiting list that offers released slots to students who could not find a free machine; and',
  'a full-semester deployment to measure changes in no-show rates and laboratory utilization.',
]));

// ---------- References ----------
add(h1('References', { pageBreakBefore: true }));
[
  'American Psychological Association. (2020). *Publication manual of the American Psychological Association* (7th ed.). https://doi.org/10.1037/0000165-000',
  'Bangor, A., Kortum, P. T., & Miller, J. T. (2008). An empirical evaluation of the System Usability Scale. *International Journal of Human-Computer Interaction, 24*(6), 574–594. https://doi.org/10.1080/10447310802205776',
  'Boehm, B. W. (1988). A spiral model of software development and enhancement. *Computer, 21*(5), 61–72. https://doi.org/10.1109/2.59',
  'Brooke, J. (1996). SUS: A "quick and dirty" usability scale. In P. W. Jordan, B. Thomas, B. A. Weerdmeester, & I. L. McClelland (Eds.), *Usability evaluation in industry* (pp. 189–194). Taylor & Francis.',
  'Chen, P. P.-S. (1976). The entity-relationship model—Toward a unified view of data. *ACM Transactions on Database Systems, 1*(1), 9–36. https://doi.org/10.1145/320434.320440',
  'Codd, E. F. (1970). A relational model of data for large shared data banks. *Communications of the ACM, 13*(6), 377–387. https://doi.org/10.1145/362384.362685',
  'Davis, F. D. (1989). Perceived usefulness, perceived ease of use, and user acceptance of information technology. *MIS Quarterly, 13*(3), 319–340. https://doi.org/10.2307/249008',
  'Django Software Foundation. (2025). *Django* (Version 5.2) [Computer software]. https://www.djangoproject.com/',
  'Fielding, R. T. (2000). *Architectural styles and the design of network-based software architectures* [Doctoral dissertation, University of California, Irvine]. https://ics.uci.edu/~fielding/pubs/dissertation/top.htm',
  'Fowler, M. (2002). *Patterns of enterprise application architecture*. Addison-Wesley.',
  'International Organization for Standardization. (2011). *Systems and software engineering—Systems and software Quality Requirements and Evaluation (SQuaRE)—System and software quality models* (ISO/IEC Standard No. 25010:2011). https://www.iso.org/standard/35733.html',
  'Krasner, G. E., & Pope, S. T. (1988). A cookbook for using the model-view controller user interface paradigm in Smalltalk-80. *Journal of Object-Oriented Programming, 1*(3), 26–49.',
  'Lewis, J. R. (2018). The System Usability Scale: Past, present, and future. *International Journal of Human-Computer Interaction, 34*(7), 577–590. https://doi.org/10.1080/10447318.2018.1455307',
  'Myers, G. J., Sandler, C., & Badgett, T. (2011). *The art of software testing* (3rd ed.). Wiley.',
  'Nielsen, J., & Landauer, T. K. (1993). A mathematical model of the finding of usability problems. In *Proceedings of the INTERACT \'93 and CHI \'93 Conference on Human Factors in Computing Systems* (pp. 206–213). Association for Computing Machinery. https://doi.org/10.1145/169059.169166',
  'OpenAI. (2026). *ChatGPT* (GPT-5 version) [Large language model]. https://chatgpt.com/',
  'OWASP Foundation. (2021). *OWASP Top 10:2021*. https://owasp.org/Top10/',
  'PostgreSQL Global Development Group. (2024). *PostgreSQL* (Version 17) [Computer software]. https://www.postgresql.org/',
  'Pressman, R. S., & Maxim, B. R. (2020). *Software engineering: A practitioner\'s approach* (9th ed.). McGraw-Hill Education.',
  'Sommerville, I. (2016). *Software engineering* (10th ed.). Pearson.',
  'World Wide Web Consortium. (2023). *Web content accessibility guidelines (WCAG) 2.2*. https://www.w3.org/TR/WCAG22/',
].forEach((r) => add(ref(r)));

// ---------- Appendices ----------
const appendix = (letter, title) => add(new D.Paragraph({ heading: D.HeadingLevel.HEADING_1, pageBreakBefore: true,
  children: [new D.TextRun(`Appendix ${letter}`), new D.TextRun({ break: 1, text: title })] }));

appendix('A', 'Requirements Questionnaire');
add(p('The questionnaire was distributed online to all students of the Department of Computer Applications in March 2026. Items 1 to 4 were multiple choice; Item 5 was open ended.'));
add(numbered([
  'Which year of the program are you in? (First / Second / Third / Fourth)',
  'Outside scheduled classes, how often do you use a department laboratory? (Never / Less than once a week / One to three times a week / More than three times a week)',
  'In the last month, how many times did you arrive at a laboratory and find no free machine? (Never / Once / Two to four times / Five or more times)',
  'Which features would be most useful to you? Select up to three. (See availability online / Book in advance / Reminders / Cancel online / Book a specific machine / Other)',
  'Describe any problem you have had with the current laboratory register.',
]));

appendix('B', 'Selected System Test Cases');
add(p('Table B1 lists a selection of the 30 system test cases. The full list is kept in the project repository.'));
add(table({ num: 'B1', title: 'Selected System Test Cases and Results', widths: [0.9, 0.9, 3.8, 2.8],
  header: ['Case', 'Req.', 'Steps and input', 'Expected result'],
  rows: [
    ['TC01', 'FR1', 'Register with a non-university email address', 'Registration refused with message'],
    ['TC05', 'FR2', 'Open grid for Lab 2 on a date 8 days ahead', 'Date not selectable'],
    ['TC09', 'FR3', 'Book a third slot on the same day', 'Booking refused: daily limit'],
    ['TC14', 'FR4', 'Cancel 10 minutes before start', 'Cancellation refused'],
    ['TC18', 'FR6', 'Assistant checks in a student at slot start', 'Status changes to Checked in'],
    ['TC22', 'FR8', 'Leave booking unchecked for 16 minutes', 'Booking released; slot shown free'],
    ['TC27', 'FR10', 'Export weekly report as CSV', 'File opens with correct totals'],
  ],
  note: 'Req. = requirement identifier from Table 3. TC14 and TC22 failed in the first run and passed after correction.' }));

appendix('C', 'Quick User Guide for Students');
add(p('This guide was printed on a single page and posted beside the QR code at each laboratory door during the test deployment.'));
add(h2('Booking a Machine'));
add(numbered([
  'Scan the QR code or open the LabSlot address in a browser and log in with your university email address.',
  'Choose a laboratory and a date. Free machines appear as links in the grid; booked machines are shaded and marked "Booked".',
  'Select a free machine at the hour you want and press **Confirm booking**. A confirmation email arrives within a minute.',
  'Arrive within 15 minutes of the start of your slot and show the confirmation to the laboratory assistant, who will check you in.',
]));
add(h2('Cancelling a Booking'));
add(p('Open **My bookings**, select the booking, and press **Cancel**. Bookings can be cancelled up to 15 minutes before they start. Cancelling early lets another student use the machine.'));
add(h2('Rules to Remember'));
add(bullets([
  'You may hold at most two bookings on the same day.',
  'A booking that is not checked in within 15 minutes is released automatically.',
  'Machines under maintenance cannot be booked; the grid marks them "Unavailable".',
]));
appendix('D', 'Project Schedule');
add(p('Figure D1 shows the project schedule from March to June 2026. Testing overlapped with the third development iteration.'));
add(figure({ num: 'D1', title: 'Gantt Chart of the Project Schedule', file: 'gantt.png', widthIn: 6.2 }));

appendix('E', 'Booking Service Code Excerpt');
add(p('The excerpt below shows the core of the booking service. Comments and logging have been shortened.'));
add(blank());
add(code(`from django.db import IntegrityError, transaction

def create_booking(user, machine_id, slot, day):
    if Booking.objects.active().filter(user=user, day=day).count() >= 2:
        raise BookingError("Daily limit of two bookings reached.")
    with transaction.atomic():
        machine = Machine.objects.select_for_update().get(pk=machine_id)
        if not machine.is_active or machine.is_blocked_on(day):
            raise BookingError("This machine is not available.")
        if Booking.objects.active().filter(machine=machine, slot=slot,
                                           day=day).exists():
            raise BookingError("This machine is no longer free.")
        try:
            return Booking.objects.create(user=user, machine=machine,
                                          slot=slot, day=day,
                                          status=Booking.CONFIRMED)
        except IntegrityError:  # unique constraint: second line of defense
            raise BookingError("This machine is no longer free.")`));


const footnotes = { 1: { children: [new D.Paragraph({ style: 'FootnoteText', children: [new D.TextRun('This is a sample report that shows APA Style (7th ed.) formatting for a project report. LabSlot, Example University, the people named, and all data are fictional. Every work in the reference list is real.')] })] } };

A.writeDoc(process.argv[2] || '../out/APA7-Sample-Project-Report.docx', { children: c, footnotes, title: TITLE }).then(() => console.log('ok'));
