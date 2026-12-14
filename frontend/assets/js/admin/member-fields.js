const year = { min: 1950 };
export const memberFields = (canStatus) => [
  ["full_name", "Full name", "text", { required: true, max: 120 }], ["email", "Email", "email", { required: true }],
  ["phone", "Phone", "tel"], ["district", "District"],
  ["category", "Membership category", "select", { options: ["student", "alumni"] }],
  ...(canStatus ? [["status", "Membership status", "select", { options: ["pending_verification", "active", "inactive", "suspended"] }]] : []),
  ["batch", "Batch"], ["university", "University"], ["department", "Department"], ["graduation_year", "Graduation year", "number", year],
  ["profession", "Profession"], ["organization", "Organisation"], ["address", "Address", "textarea", { wide: true }],
];
