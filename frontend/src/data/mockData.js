export const CATEGORIES = [
  "Identity & KYC",
  "Banking & Finance",
  "Land & Legal / Property",
  "Personal Documents",
  "Spam / Junk",
];

export const STATUSES = [
  "Valid",
  "Expiring Soon",
  "Expired",
  "Needs Review",
  "Stored",
];

export const INITIAL_DOCUMENTS = [
  {
    id: "SYNTH-DOC-000101",
    filename: "Passport_Bio_Extract_2025.pdf",
    title: "Republic Passport Bio Summary",
    category: "Identity & KYC",
    holderName: "Aarav Deshmukh",
    maskedNumber: "SYNTH-PASS-000101",
    issueDate: "2022-03-14",
    expiryDate: "2027-01-10",
    uploadDate: "2026-11-28",
    status: "Expiring Soon",
    confirmedByUser: true,
    confidence: 0.96,
    fileType: "PDF",
    fileSizeKb: 420,
    pages: 2,
    issuingOrg: "Passport Office Vindhyapur",
    extraMetadata: {
      phone: "+91-XXXXX-XXXXX",
      countryCode: "SYN",
    },
    previewExcerpt:
      "REPUBLIC PASSPORT OFFICE — TRAVEL DOCUMENT BIO DATA. Passport No: SYNTH-PASS-000101. Holder: Aarav Deshmukh. Date of Issue: 14-Mar-2022. Date of Expiry: 10-Jan-2027.",
  },
  {
    id: "SYNTH-DOC-000102",
    filename: "Civic_Identity_Card_Masked.png",
    title: "National Civic Identity Extract",
    category: "Identity & KYC",
    holderName: "Meera Krishnan",
    maskedNumber: "XXXX-XXXX-0000",
    issueDate: "2023-07-19",
    expiryDate: null,
    uploadDate: "2026-11-25",
    status: "Valid",
    confirmedByUser: true,
    confidence: 0.94,
    fileType: "PNG",
    fileSizeKb: 685,
    pages: 1,
    issuingOrg: "National Civic Identity Registry",
    extraMetadata: {
      phone: "+91-XXXXX-XXXXX",
    },
    previewExcerpt:
      "NATIONAL CIVIC IDENTITY REGISTRY — CITIZEN IDENTITY EXTRACT. Name: Meera Krishnan. Civic ID Number: XXXX-XXXX-0000. Address: 28 Cedar Block B, Kaverinagar.",
  },
  {
    id: "SYNTH-DOC-000103",
    filename: "Aurelia_Bank_Statement_Nov2026.pdf",
    title: "Savings Account Monthly Statement",
    category: "Banking & Finance",
    holderName: "Aarav Deshmukh",
    maskedNumber: "XXXX-XXXX-XXXX",
    issueDate: "2026-11-30",
    expiryDate: null,
    uploadDate: "2026-11-30",
    status: "Valid",
    confirmedByUser: true,
    confidence: 0.98,
    fileType: "PDF",
    fileSizeKb: 312,
    pages: 3,
    issuingOrg: "Aurelia National Bank",
    extraMetadata: {
      ifscCode: "SYNTH0000000",
      closingBalance: "INR 1,18,450.00",
    },
    previewExcerpt:
      "AURELIA NATIONAL BANK — MONTHLY SAVINGS ACCOUNT STATEMENT. Account No: XXXX-XXXX-XXXX | IFSC: SYNTH0000000. Opening Balance: INR 48,200.00. Closing Balance: INR 1,18,450.00.",
  },
  {
    id: "SYNTH-DOC-000104",
    filename: "Residential_Lease_Agreement_2025.pdf",
    title: "Leave & License Rental Agreement",
    category: "Land & Legal / Property",
    holderName: "Aarav Deshmukh",
    maskedNumber: "SYNTH-LEASE-000104",
    issueDate: "2025-12-01",
    expiryDate: "2026-12-22",
    uploadDate: "2026-11-22",
    status: "Expiring Soon",
    confirmedByUser: true,
    confidence: 0.93,
    fileType: "PDF",
    fileSizeKb: 910,
    pages: 5,
    issuingOrg: "Sub-Registrar Vindhyapur",
    extraMetadata: {
      surveyNumber: "SYNTH-SURV-0104",
      monthlyRent: "INR 24,000.00",
    },
    previewExcerpt:
      "RESIDENTIAL LEAVE AND LICENSE / RENTAL AGREEMENT. Survey Ref: SYNTH-SURV-0104. Monthly License Fee: INR 24,000.00. Expiry Date: 22-Dec-2026. Two months written notice required.",
  },
  {
    id: "SYNTH-DOC-000105",
    filename: "Health_Shield_Policy_2025.pdf",
    title: "Personal Health Insurance Schedule",
    category: "Personal Documents",
    holderName: "Meera Krishnan",
    maskedNumber: "SYNTH-POL-000105",
    issueDate: "2025-10-15",
    expiryDate: "2026-10-15",
    uploadDate: "2026-11-18",
    status: "Expired",
    confirmedByUser: true,
    confidence: 0.91,
    fileType: "PDF",
    fileSizeKb: 540,
    pages: 2,
    issuingOrg: "Synthetic Shield Assurance Co.",
    extraMetadata: {
      sumInsured: "INR 5,00,000.00",
    },
    previewExcerpt:
      "SYNTHETIC SHIELD ASSURANCE CO. — PERSONAL HEALTH INSURANCE POLICY SCHEDULE. Policy Number: SYNTH-POL-000105. Policy Expiry Date: 15-Oct-2026. Sum Insured: INR 5,00,000.00.",
  },
  {
    id: "SYNTH-DOC-000106",
    filename: "Driving_Licence_Scan.jpg",
    title: "State Driving Licence Extract",
    category: "Identity & KYC",
    holderName: "Rohan Kulkarni",
    maskedNumber: "SYNTH-DL-000106",
    issueDate: "2021-06-10",
    expiryDate: "2026-12-18",
    uploadDate: "2026-11-29",
    status: "Needs Review",
    confirmedByUser: false,
    confidence: 0.78,
    fileType: "JPG",
    fileSizeKb: 790,
    pages: 1,
    issuingOrg: "RTO Sahyadripur",
    extraMetadata: {
      vehicleClass: "LMV, MCWG",
    },
    previewExcerpt:
      "[DEMO OCR SAMPLE] STATE TRANSPORT & LICENSING AUTHORITY. Licence Number: SYNTH-DL-000106. Valid Till: 18-Dec-2026. Authorised Vehicle Classes: LMV, MCWG.",
  },
  {
    id: "SYNTH-DOC-000107",
    filename: "MSc_Sem5_Grade_Transcript.pdf",
    title: "University Semester Transcript",
    category: "Personal Documents",
    holderName: "Aarav Deshmukh",
    maskedNumber: "SYNTH-MARK-000107",
    issueDate: "2026-05-20",
    expiryDate: null,
    uploadDate: "2026-11-20",
    status: "Stored",
    confirmedByUser: true,
    confidence: 0.95,
    fileType: "PDF",
    fileSizeKb: 265,
    pages: 1,
    issuingOrg: "Kaveri Institute of Theoretical Sciences",
    extraMetadata: {
      cgpa: "9.24 / 10.00",
    },
    previewExcerpt:
      "KAVERI INSTITUTE OF THEORETICAL SCIENCES — SEMESTER GRADE STATEMENT. Algorithms & Complexity Theory: O. Statistical Machine Learning: A+. CGPA: 9.24 / 10.00.",
  },
  {
    id: "SYNTH-DOC-000108",
    filename: "Fixed_Deposit_Advice_2026.txt",
    title: "Term Deposit Receipt",
    category: "Banking & Finance",
    holderName: "Meera Krishnan",
    maskedNumber: "SYNTH-FDR-000108",
    issueDate: "2026-01-20",
    expiryDate: "2027-01-20",
    uploadDate: "2026-11-15",
    status: "Valid",
    confirmedByUser: false,
    confidence: 0.87,
    fileType: "TXT",
    fileSizeKb: 18,
    pages: 1,
    issuingOrg: "Vindhya Mercantile Bank",
    extraMetadata: {
      ifscCode: "SYNTH0000000",
      principal: "INR 2,50,000.00",
    },
    previewExcerpt:
      "VINDHYA MERCANTILE BANK — TERM / FIXED DEPOSIT RECEIPT. Certificate No: SYNTH-FDR-000108. Principal Amount: INR 2,50,000.00. Interest Rate: 7.45% p.a. Maturity: 20-Jan-2027.",
  },
  {
    id: "SYNTH-DOC-000109",
    filename: "Municipal_Property_Tax_2026.pdf",
    title: "Municipal Property Tax Receipt",
    category: "Land & Legal / Property",
    holderName: "Rohan Kulkarni",
    maskedNumber: "SYNTH-PTAX-000109",
    issueDate: "2026-04-08",
    expiryDate: "2027-03-31",
    uploadDate: "2026-11-10",
    status: "Valid",
    confirmedByUser: true,
    confidence: 0.92,
    fileType: "PDF",
    fileSizeKb: 380,
    pages: 1,
    issuingOrg: "Vindhyapur Municipal Corporation",
    extraMetadata: {
      surveyNumber: "SYNTH-SURV-0109",
      taxPaid: "INR 8,450.00",
    },
    previewExcerpt:
      "VINDHYAPUR MUNICIPAL CORPORATION — PROPERTY TAX PAYMENT RECEIPT. Survey / Khata Number: SYNTH-SURV-0109. Tax Paid: INR 8,450.00. Assessment Year: 2025-26.",
  },
  {
    id: "SYNTH-DOC-000110",
    filename: "KYC_Suspended_Alert_Email.txt",
    title: "Suspicious KYC Suspension Alert",
    category: "Spam / Junk",
    holderName: "Unverified Sender",
    maskedNumber: "SYNTH-SPAM-000110",
    issueDate: "2026-11-29",
    expiryDate: null,
    uploadDate: "2026-11-29",
    status: "Needs Review",
    confirmedByUser: false,
    confidence: 0.89,
    fileType: "TXT",
    fileSizeKb: 12,
    pages: 1,
    issuingOrg: "Unverified Sender",
    extraMetadata: {
      flaggedDomain: "kyc-update-fast.example.invalid",
    },
    previewExcerpt:
      "URGENT ACTION REQUIRED: YOUR KYC VERIFICATION EXPIRES IN 24 HOURS! Click http://kyc-update-fast.example.invalid/verify-now to submit OTP immediately.",
  },
];

export const INITIAL_ACTIVITY = [
  {
    id: "ACT-01",
    action: "Uploaded & Classified (Sample)",
    documentTitle: "Savings Account Monthly Statement",
    category: "Banking & Finance",
    timestamp: "2026-11-30 18:40",
    detail: "Draft card confirmed by user with IFSC SYNTH0000000.",
  },
  {
    id: "ACT-02",
    action: "Flagged Potential Spam",
    documentTitle: "Suspicious KYC Suspension Alert",
    category: "Spam / Junk",
    timestamp: "2026-11-29 14:15",
    detail: "Matched phishing indicators; marked Needs Review.",
  },
  {
    id: "ACT-03",
    action: "Needs Metadata Review",
    documentTitle: "State Driving Licence Extract",
    category: "Identity & KYC",
    timestamp: "2026-11-29 11:05",
    detail: "Expiry date 2026-12-18 flagged as approaching.",
  },
  {
    id: "ACT-04",
    action: "Confirmed by You",
    documentTitle: "Republic Passport Bio Summary",
    category: "Identity & KYC",
    timestamp: "2026-11-28 16:22",
    detail: "User verified masked document ID SYNTH-PASS-000101.",
  },
];

export const DEMO_RAG_SUGGESTIONS = [
  {
    label: "What is the monthly rent and expiry date in my rental agreement?",
    scope: "all",
  },
  {
    label: "What is the closing balance and IFSC in my November bank statement?",
    scope: "all",
  },
  {
    label: "Which documents are expired or expiring soon?",
    scope: "all",
  },
  {
    label: "What is my blood group or medical prescription dosage? (Unsupported test)",
    scope: "all",
  },
];

export function buildDemoRagResponse(question, scopeId, documents) {
  const q = question.toLowerCase();
  const scopedDocs =
    scopeId === "all" ? documents : documents.filter((doc) => doc.id === scopeId);

  if (q.includes("rent") || q.includes("lease") || q.includes("agreement")) {
    const lease = scopedDocs.find((d) => d.id === "SYNTH-DOC-000104");
    if (lease) {
      return {
        grounded: true,
        answer:
          "Based on your Leave & License Rental Agreement, the monthly license fee is INR 24,000.00 (Survey Ref: SYNTH-SURV-0104), and the agreement expires on 2026-12-22 with a two-month written notice requirement.",
        citations: [
          {
            documentId: lease.id,
            documentName: lease.filename,
            page: 1,
            snippet:
              "Monthly License Fee: INR 24,000.00. Expiry Date: 22-Dec-2026. Two months written notice required.",
          },
          {
            documentId: lease.id,
            documentName: lease.filename,
            page: 2,
            snippet: "Property Survey Ref: SYNTH-SURV-0104 — Sub-Registrar Vindhyapur.",
          },
        ],
      };
    }
  }

  if (q.includes("balance") || q.includes("ifsc") || q.includes("bank") || q.includes("statement")) {
    const stmt = scopedDocs.find((d) => d.id === "SYNTH-DOC-000103");
    if (stmt) {
      return {
        grounded: true,
        answer:
          "Your Aurelia National Bank monthly statement (account XXXX-XXXX-XXXX, IFSC SYNTH0000000) shows an opening balance of INR 48,200.00 and a closing balance of INR 1,18,450.00.",
        citations: [
          {
            documentId: stmt.id,
            documentName: stmt.filename,
            page: 1,
            snippet:
              "Account No: XXXX-XXXX-XXXX | IFSC: SYNTH0000000. Opening Balance: INR 48,200.00. Closing Balance: INR 1,18,450.00.",
          },
        ],
      };
    }
  }

  if (q.includes("expir") || q.includes("valid") || q.includes("renew")) {
    const expiring = scopedDocs.filter(
      (d) => d.status === "Expiring Soon" || d.status === "Expired"
    );
    if (expiring.length > 0) {
      const summary = expiring
        .map((d) => `${d.title} (${d.status}, expiry ${d.expiryDate})`)
        .join("; ");
      return {
        grounded: true,
        answer: `Found ${expiring.length} document(s) requiring attention in the selected scope: ${summary}.`,
        citations: expiring.map((d) => ({
          documentId: d.id,
          documentName: d.filename,
          page: 1,
          snippet: `${d.title} — Expiry Date: ${d.expiryDate} (${d.status}).`,
        })),
      };
    }
  }

  if (q.includes("cgpa") || q.includes("transcript") || q.includes("grade") || q.includes("marksheet")) {
    const transcript = scopedDocs.find((d) => d.id === "SYNTH-DOC-000107");
    if (transcript) {
      return {
        grounded: true,
        answer:
          "Your Semester Grade Statement from Kaveri Institute of Theoretical Sciences reports a CGPA of 9.24 / 10.00, with grade O in Algorithms & Complexity Theory and A+ in Statistical Machine Learning.",
        citations: [
          {
            documentId: transcript.id,
            documentName: transcript.filename,
            page: 1,
            snippet:
              "Algorithms & Complexity Theory: O. Statistical Machine Learning: A+. CGPA: 9.24 / 10.00.",
          },
        ],
      };
    }
  }

  // Explicit grounded abstention when sufficient evidence is unavailable
  return {
    grounded: false,
    answer:
      "I could not find sufficient evidence in the selected documents to answer this question. (Demo abstention: in Day 2, FAISS similarity thresholds and evidence validation will enforce this on real indexed chunks.)",
    citations: [],
  };
}
