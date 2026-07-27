const environment = process.env.APP_ENV || "development";
const port = process.env.APP_PORT || "5173";

console.log(`[frontend] Environment: ${environment}`);
console.log(`[frontend] Port: ${port}`);
console.log("[frontend] Frontend environment ready.");
