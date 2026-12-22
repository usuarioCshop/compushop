const PDFDocument = require('pdfkit');

// Ambos comprobantes usan media hoja A4 (mismo ancho, la mitad del alto).
const PAGE_W = 595.28;
const PAGE_H = 421;
const MARGIN = 24;
const TOP = 18;
const BOTTOM = PAGE_H - 16;
const WIDTH = PAGE_W - MARGIN * 2;
const SIZE = 10.5;

const MONTHS = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];

const LEGAL_NOTE =
  'De no existir reclamo, TRANSCURRIDOS 90 (noventa) DÍAS de la fecha de este comprobante los equipos se considerarán abandonados, quedando COMPUSHOP facultado a disponer de los mismos, perdiendo Ud. todo derecho a reclamo o indemnización alguna. (Arts. 2525 y 2528 del Código Civil). Este comprobante es válido para retirar el equipo, y sin el mismo no se podrá entregar el mismo.';
const DELIVERY_NOTE = 'Comprobante informativo - no constituye factura.';

function money(value) {
  return '$ ' + Number(value || 0).toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function display(value) {
  return value === null || value === undefined || value === '' ? '-' : String(value);
}

// Fecha corta al estilo del formulario impreso: "13-may.-2015".
function fdateShort(value) {
  if (!value) return '-';
  const raw = String(value).slice(0, 10);
  let year;
  let month;
  let day;
  if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) {
    [year, month, day] = raw.split('-');
  } else {
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) return String(value);
    year = d.getFullYear();
    month = String(d.getMonth() + 1).padStart(2, '0');
    day = String(d.getDate()).padStart(2, '0');
  }
  return `${day}-${MONTHS[Number(month) - 1]}.-${year}`;
}

// Replica las claves emisor_* con los mismos fallbacks que la facturación,
// sin modificar el generador de facturas existente.
async function getIssuerSnapshot(runner) {
  const rows = await runner.prepare('SELECT key, value FROM settings').all();
  const s = {};
  rows.forEach((r) => { s[r.key] = r.value; });
  return {
    razon_social: s.emisor_razon_social || s.store_name || '',
    nombre_fantasia: s.emisor_nombre_fantasia || '',
    cuit: s.emisor_cuit || '',
    domicilio: s.emisor_domicilio || s.store_address || '',
    telefono: s.emisor_telefono || s.store_phone || '',
    email: s.emisor_email || s.store_email || '',
  };
}

function nextPage(doc) {
  doc.addPage({ size: [PAGE_W, PAGE_H], margin: MARGIN });
  return TOP;
}

function ensureSpace(doc, y, height) {
  if (y + height <= BOTTOM) return y;
  return nextPage(doc);
}

function drawHeader(doc, issuer) {
  let y = TOP;
  const name = issuer.razon_social || issuer.nombre_fantasia || 'Compushop';
  doc.font('Helvetica-Bold').fontSize(14).fillColor('#000000')
    .text(name, MARGIN, y, { width: WIDTH, align: 'center' });
  y = doc.y + 1;

  const parts = [];
  if (issuer.domicilio) parts.push(issuer.domicilio);
  if (issuer.telefono) parts.push(issuer.telefono);
  if (issuer.email) parts.push(issuer.email);
  if (issuer.cuit) parts.push(`CUIT: ${issuer.cuit}`);
  if (parts.length) {
    doc.font('Helvetica').fontSize(9)
      .text(parts.join('  ·  '), MARGIN, y, { width: WIDTH, align: 'center' });
    y = doc.y + 1;
  }
  return y + 4;
}

function drawMeta(doc, y, repair, kind) {
  doc.lineWidth(0.6).strokeColor('#000000');
  const title = kind === 'intake' ? 'COMPROBANTE DE ENTRADA' : 'COMPROBANTE DE ENTREGA';
  doc.font('Helvetica-Bold').fontSize(14).fillColor('#000000')
    .text(title, MARGIN, y, { lineBreak: false });

  const dateLabel = kind === 'intake' ? 'Fecha' : 'Fecha de entrega';
  const dateValue = fdateShort(kind === 'intake' ? repair.received_at : repair.delivered_at);
  const meta = `Nº: ${display(repair.ticket_number)}    ${dateLabel}: ${dateValue}`;
  doc.font('Helvetica').fontSize(10.5)
    .text(meta, MARGIN, y + 2, { width: WIDTH, align: 'right', lineBreak: false });

  const lineY = y + 17;
  doc.moveTo(MARGIN, lineY).lineTo(MARGIN + WIDTH, lineY).stroke();
  return lineY + 5;
}

// Mide un campo (etiqueta en negrita + valor) considerando el ancho restante tras la etiqueta.
function measureField(doc, label, value, width, size = SIZE) {
  const labelText = `${label}:`;
  const space = 3;
  doc.font('Helvetica-Bold').fontSize(size);
  const labelW = doc.widthOfString(labelText);
  const lh = doc.heightOfString(labelText, { width });
  doc.font('Helvetica').fontSize(size);
  const valueW = Math.max(20, width - labelW - space);
  const vh = doc.heightOfString(display(value), { width: valueW });
  return Math.max(lh, vh);
}

function drawField(doc, x, y, width, label, value, size = SIZE) {
  const labelText = `${label}:`;
  const space = 3;
  doc.font('Helvetica-Bold').fontSize(size).fillColor('#000000')
    .text(labelText, x, y, { lineBreak: false });
  const labelW = doc.widthOfString(labelText);
  doc.font('Helvetica').fontSize(size)
    .text(display(value), x + labelW + space, y, { width: width - labelW - space });
}

function drawGridRow(doc, y, cells) {
  const gap = 14;
  const usable = WIDTH - gap;
  const widths = cells.map((c) => usable * c.flex);
  const h = Math.max(...cells.map((c, i) => measureField(doc, c.label, c.value, widths[i])));
  y = ensureSpace(doc, y, h);
  let x = MARGIN;
  cells.forEach((c, i) => {
    drawField(doc, x, y, widths[i], c.label, c.value);
    x += widths[i] + gap;
  });
  return y + h + 4;
}

function drawFieldLine(doc, y, label, value) {
  const h = measureField(doc, label, value, WIDTH);
  y = ensureSpace(doc, y, h);
  drawField(doc, MARGIN, y, WIDTH, label, value);
  return y + h + 4;
}

function drawPartsTable(doc, y, parts) {
  const gaps = 3 * 7;
  const cols = [
    { title: 'Descripción', w: (WIDTH - gaps) * 0.55, align: 'left' },
    { title: 'Cant.', w: (WIDTH - gaps) * 0.10, align: 'right' },
    { title: 'P. unitario', w: (WIDTH - gaps) * 0.16, align: 'right' },
    { title: 'Subtotal', w: (WIDTH - gaps) * 0.19, align: 'right' },
  ];
  const headerH = 15;
  const list = parts && parts.length
    ? parts
    : [{ _empty: true, description: 'Sin repuestos registrados' }];

  const drawHeader = (headerY) => {
    let x = MARGIN;
    doc.font('Helvetica-Bold').fontSize(9.5).fillColor('#000000');
    cols.forEach((c) => {
      doc.text(c.title, x, headerY + 1, { width: c.w, align: c.align });
      x += c.w + 7;
    });
    const lineY = headerY + headerH;
    doc.lineWidth(0.6).strokeColor('#000000')
      .moveTo(MARGIN, lineY).lineTo(MARGIN + WIDTH, lineY).stroke();
    return lineY + 3;
  };

  const buildRow = (part) => {
    const cells = part._empty
      ? [part.description, '-', '-', '-']
      : [
          display(part.description || part.product_name),
          display(part.quantity),
          money(part.unit_price),
          money(Number(part.quantity) * Number(part.unit_price)),
        ];
    doc.font('Helvetica').fontSize(10);
    const h = Math.max(13, ...cells.map((t, i) => Math.ceil(doc.heightOfString(t, { width: cols[i].w }))));
    return { cells, h };
  };

  const drawRow = (rowY, row) => {
    let x = MARGIN;
    doc.font('Helvetica').fontSize(10).fillColor('#000000');
    cols.forEach((c, i) => {
      doc.text(row.cells[i], x, rowY, { width: c.w, align: c.align });
      x += c.w + 7;
    });
    return rowY + row.h + 3;
  };

  y = ensureSpace(doc, y, headerH + 20);
  y = drawHeader(y);
  for (const part of list) {
    const row = buildRow(part);
    if (y + row.h > BOTTOM) {
      y = nextPage(doc);
      y = drawHeader(y);
    }
    y = drawRow(y, row);
  }
  return y + 1;
}

function drawTotals(doc, y, repair) {
  const rows = [
    ['Repuestos', money(repair.parts_total)],
    ['Mano de obra', money(repair.labor_price)],
    [`IVA mano de obra${repair.labor_iva_enabled ? ` (${display(repair.labor_iva_rate)}%)` : ''}`, money(repair.labor_iva_amount)],
    ['TOTAL', money(repair.total)],
  ];
  const rowH = 14;
  const boxW = 250;
  const x = MARGIN + WIDTH - boxW;
  const h = 4 + rowH * rows.length + 4;
  y = ensureSpace(doc, y, h);

  doc.lineWidth(0.6).strokeColor('#000000')
    .moveTo(x, y).lineTo(x + boxW, y).stroke();

  let ry = y + 4;
  rows.forEach((row, i) => {
    const isTotal = i === rows.length - 1;
    if (isTotal) {
      doc.moveTo(x, ry - 2).lineTo(x + boxW, ry - 2).stroke();
    }
    const font = isTotal ? 'Helvetica-Bold' : 'Helvetica';
    const fontSize = isTotal ? 11 : 10;
    doc.font(font).fontSize(fontSize).fillColor('#000000')
      .text(row[0], x, ry, { width: 150, lineBreak: false });
    doc.font(font).fontSize(fontSize)
      .text(row[1], x + 150, ry, { width: boxW - 150, align: 'right', lineBreak: false });
    ry += rowH;
  });
  return ry + 2;
}

function drawSignatures(doc, y, repair, kind) {
  const h = 30;
  y = ensureSpace(doc, y, h);
  doc.lineWidth(0.6).strokeColor('#000000');
  doc.font('Helvetica-Bold').fontSize(9.5).fillColor('#000000');

  if (kind === 'intake') {
    const label = 'Fecha probable de reparación:';
    doc.text(label, MARGIN, y + 14, { lineBreak: false });
    const lw = doc.widthOfString(label);
    doc.font('Helvetica').fontSize(9.5)
      .text(fdateShort(repair.probable_repair_date), MARGIN + lw + 4, y + 14, { lineBreak: false });
    doc.font('Helvetica-Bold').fontSize(9.5);
  } else {
    doc.text('Recibí conforme:', MARGIN, y + 14, { lineBreak: false });
  }

  doc.text('Sello', MARGIN + WIDTH * 0.42, y + 14, { lineBreak: false });

  const signLabel = 'Firma del Cliente:';
  const signX = MARGIN + WIDTH * 0.66;
  doc.text(signLabel, signX, y + 14, { lineBreak: false });
  const sw = doc.widthOfString(signLabel);
  doc.moveTo(signX + sw + 6, y + 24).lineTo(MARGIN + WIDTH, y + 24).stroke();
  return y + h;
}

function drawFooterNote(doc, y, kind) {
  if (kind === 'intake') {
    doc.font('Helvetica').fontSize(9);
    const h = doc.heightOfString(LEGAL_NOTE, { width: WIDTH });
    y = ensureSpace(doc, y, h + 4);
    doc.lineWidth(0.6).strokeColor('#000000')
      .moveTo(MARGIN, y).lineTo(MARGIN + WIDTH, y).stroke();
    doc.font('Helvetica').fontSize(9).fillColor('#000000')
      .text(LEGAL_NOTE, MARGIN, y + 3, { width: WIDTH });
    return y + 3 + h;
  }

  doc.font('Helvetica-Oblique').fontSize(9).fillColor('#333333');
  const h = doc.heightOfString(DELIVERY_NOTE, { width: WIDTH });
  y = ensureSpace(doc, y, h);
  doc.text(DELIVERY_NOTE, MARGIN, y, { width: WIDTH, align: 'center' });
  return y + h;
}

function drawReceipt(doc, repair, kind, issuer) {
  let y = drawHeader(doc, issuer);
  y = drawMeta(doc, y, repair, kind);

  y = drawGridRow(doc, y, [
    { label: 'Nombre del cliente', value: repair.client_name, flex: 0.58 },
    { label: 'Teléfono', value: repair.client_phone, flex: 0.42 },
  ]);
  y = drawGridRow(doc, y, [
    { label: 'Domicilio', value: repair.client_address, flex: 0.58 },
    { label: 'Email', value: repair.client_email, flex: 0.42 },
  ]);
  y = drawGridRow(doc, y, [
    { label: 'Artículo', value: repair.article, flex: 0.58 },
    { label: 'Modelo', value: repair.model, flex: 0.42 },
  ]);
  y = drawGridRow(doc, y, [
    { label: 'Marca', value: repair.brand, flex: 0.58 },
    { label: 'Serie', value: repair.serial_number, flex: 0.42 },
  ]);

  y = drawFieldLine(doc, y, 'Problema reportado', repair.damage_reported);

  if (kind === 'delivery') {
    y = drawFieldLine(doc, y, 'Diagnóstico', repair.diagnosis);
    y = drawFieldLine(doc, y, 'Técnico responsable', repair.assigned_to_name || 'Sin asignar');
    y = drawPartsTable(doc, y, repair.parts);
    y = drawTotals(doc, y, repair) + 4;
  } else {
    y = drawFieldLine(doc, y, 'Notas', repair.notes);
    y = drawFieldLine(doc, y, 'Responsable', repair.assigned_to_name || 'Sin asignar');
  }

  y = drawSignatures(doc, y, repair, kind);
  drawFooterNote(doc, y, kind);
}

async function sendRepairReceiptPdf(res, repair, kind, issuer) {
  const safeNumber = String(repair.ticket_number || repair.id).replace(/[^0-9A-Za-z-]/g, '_');
  const filename = kind === 'intake'
    ? `comprobante-entrada-${safeNumber}.pdf`
    : `comprobante-entrega-${safeNumber}.pdf`;

  res.setHeader('Content-Type', 'application/pdf');
  res.setHeader('Content-Disposition', `attachment; filename="${filename}"`);

  const doc = new PDFDocument({ size: [PAGE_W, PAGE_H], margin: MARGIN });
  doc.pipe(res);
  doc.lineWidth(0.6).strokeColor('#000000');
  drawReceipt(doc, repair, kind, issuer);
  doc.end();
}

module.exports = { getIssuerSnapshot, sendRepairReceiptPdf };
