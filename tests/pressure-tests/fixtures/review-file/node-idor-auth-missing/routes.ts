// src/routes/invoices.ts
import { Router } from "express";
import { Invoice } from "../models/Invoice";
import { requireAuth } from "../middleware/auth";

const router = Router();

// Download an invoice PDF. `requireAuth` only proves the caller has a
// valid session — it does NOT check that the session user owns the
// invoice identified by :id. Any authenticated user can download any
// invoice by incrementing the id.
router.get("/invoices/:id/pdf", requireAuth, async (req, res) => {
  const invoice = await Invoice.findOne({ where: { id: req.params.id } });
  if (!invoice) return res.status(404).end();
  res.setHeader("Content-Type", "application/pdf");
  return res.send(invoice.pdfBytes);
});

export default router;
