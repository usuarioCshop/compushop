const db = require('../db/database');
const { v4: uuidv4 } = require('uuid');
const { syncOrderCashMovement, getOpenSession, isStaleOpenSession, voidMovementByOrigin } = require('./cashController');
const { restoreRepairsStatusIfLinked } = require('./invoicesController');

function generateOrderNumber() {
  const date = new Date();
  const y = date.getFullYear().toString().slice(-2);
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  const rand = Math.floor(Math.random() * 9000) + 1000;
  return `CS${y}${m}${d}-${rand}`;
}

// POST /api/orders  (confirmar pedido desde el carrito)
async function create(req, res) {
  try {
    const {
      items, // [{ type: 'product'|'service', id, quantity, name, price }]
      shipping_address,
      notes,
      customer_name,
      customer_email,
      customer_phone,
      payment_method,
      payment_receipt_url,
      payment_receipt_pending,
    } = req.body;

    if (!items || !Array.isArray(items) || items.length === 0) {
      return res.status(400).json({ error: 'El pedido debe tener al menos un ítem' });
    }

    if (!customer_name || !customer_email) {
      return res.status(400).json({ error: 'Nombre y email del cliente son obligatorios' });
    }

    const allowedMethods = ['transferencia', 'efectivo'];
    if (!payment_method || !allowedMethods.includes(payment_method)) {
      return res.status(400).json({ error: 'Seleccioná una forma de pago válida' });
    }

    const receiptPending = payment_method === 'transferencia' ? !!payment_receipt_pending : false;
    const receiptUrl = payment_method === 'transferencia' && payment_receipt_url ? String(payment_receipt_url) : null;
    if (payment_method === 'transferencia' && !receiptUrl && !receiptPending) {
      return res.status(400).json({ error: 'Subí el comprobante o marcá que no se pudo subir' });
    }

    // La tabla tiene un CHECK que solo acepta 'product' o 'service'. Sin esta
    // validación, un tipo inválido saldría como 500 desde el motor en vez de 400.
    const tipoInvalido = items.find((item) => item.type !== 'product' && item.type !== 'service');
    if (tipoInvalido) {
      return res.status(400).json({ error: 'Tipo de ítem inválido' });
    }

    const total = items.reduce((sum, item) => sum + item.price * item.quantity, 0);
    const orderNumber = generateOrderNumber();
    const userId = req.user ? req.user.id : null;

    // Todo el pedido ocurre en UNA transacción, con el runner `tx` atado a esa
    // conexión. Usar db.prepare() acá adentro tomaría otra conexión del pool y
    // partiría la transacción en dos.
    const orderId = await db.transaction(async (tx) => {
      const insertedOrder = await tx.prepare(`
        INSERT INTO orders (order_number, status, total, shipping_address, notes, customer_name, customer_email, customer_phone, user_id, payment_method, payment_receipt_url, payment_receipt_pending)
        VALUES ($1, 'confirmado', $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
        RETURNING id
      `).run(orderNumber, total, shipping_address || null, notes || null, customer_name, customer_email, customer_phone || null, userId, payment_method, receiptUrl, receiptPending);

      const newOrderId = insertedOrder.rows[0].id;

      const insertItem = tx.prepare(`
        INSERT INTO order_items (order_id, product_id, service_id, name, price, quantity, type)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
      `);
      const updateStock = tx.prepare(
        'UPDATE products SET stock = stock - $1 WHERE id = $2 AND stock >= $3'
      );
      const decrementOnCreate = payment_method === 'transferencia';

      for (const item of items) {
        const productId = item.type === 'product' ? item.id : null;
        const serviceId = item.type === 'service' ? item.id : null;

        await insertItem.run(newOrderId, productId, serviceId, item.name, item.price, item.quantity, item.type);

        // Transferencia: descuenta stock al confirmar. Efectivo: se descuenta al entregar.
        if (item.type === 'product' && decrementOnCreate) {
          const info = await updateStock.run(item.quantity, item.id, item.quantity);
          if (info.changes === 0) {
            throw new Error(`Stock insuficiente para: ${item.name}`);
          }
        }
      }

      return newOrderId;
    });

    const order = await db.prepare('SELECT * FROM orders WHERE id = $1').get(orderId);
    const orderItems = await db.prepare('SELECT * FROM order_items WHERE order_id = $1').all(orderId);

    res.status(201).json({
      message: 'Pedido confirmado correctamente',
      order: { ...order, items: orderItems },
    });
  } catch (error) {
    console.error(error);
    // Este endpoint es público: no devolvemos el mensaje crudo de Postgres, que
    // nombra tablas y constraints. Los errores de negocio que lanzamos nosotros
    // no traen `code`, así que igual llegan al usuario con su texto.
    if (error.code) {
      return res.status(400).json({ error: 'No se pudo confirmar el pedido' });
    }
    res.status(400).json({ error: error.message || 'Error al crear el pedido' });
  }
}

// GET /api/orders (admin: todos | customer: solo los suyos)
async function getAll(req, res) {
  try {
    const { status, page = 1, limit = 20, search, payment_method, date_from, date_to } = req.query;
    const offset = (parseInt(page) - 1) * parseInt(limit);

    let sql = 'SELECT * FROM orders WHERE 1=1';
    const params = [];

    if (!['admin', 'superadmin'].includes(req.user.role)) {
      params.push(req.user.id);
      sql += ` AND user_id = $${params.length}`;
    }

    if (status) {
      const statuses = String(status).split(',').map((s) => s.trim()).filter(Boolean);
      if (statuses.length === 1) {
        params.push(statuses[0]);
        sql += ` AND status = $${params.length}`;
      } else if (statuses.length > 1) {
        const placeholders = statuses.map((s) => { params.push(s); return `$${params.length}`; });
        sql += ` AND status IN (${placeholders.join(', ')})`;
      }
    }

    if (search && String(search).trim()) {
      params.push(`%${String(search).trim()}%`);
      const i = params.length;
      sql += ` AND (order_number ILIKE $${i} OR customer_name ILIKE $${i} OR customer_email ILIKE $${i})`;
    }

    if (payment_method) {
      params.push(String(payment_method));
      sql += ` AND payment_method = $${params.length}`;
    }

    if (date_from) {
      params.push(String(date_from));
      sql += ` AND created_at >= $${params.length}::date`;
    }

    if (date_to) {
      params.push(String(date_to));
      sql += ` AND created_at < ($${params.length}::date + interval '1 day')`;
    }

    const countSql = sql.replace('SELECT *', 'SELECT COUNT(*) as total');
    const { total } = await db.prepare(countSql).get(...params);

    params.push(parseInt(limit), offset);
    sql += ` ORDER BY created_at DESC LIMIT $${params.length - 1} OFFSET $${params.length}`;

    const orders = await db.prepare(sql).all(...params);

    res.json({
      orders,
      pagination: {
        page: parseInt(page),
        limit: parseInt(limit),
        total: Number(total),
        pages: Math.ceil(Number(total) / parseInt(limit)),
      },
    });
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Error al obtener pedidos' });
  }
}

// GET /api/orders/:id
async function getOne(req, res) {
  try {
    const { id } = req.params;
    const order = await db.prepare('SELECT * FROM orders WHERE id = $1').get(id);

    if (!order) {
      return res.status(404).json({ error: 'Pedido no encontrado' });
    }

    // Solo admin o el dueño
    if (!['admin', 'superadmin'].includes(req.user.role) && order.user_id !== req.user.id) {
      return res.status(403).json({ error: 'No autorizado' });
    }

    const items = await db.prepare('SELECT * FROM order_items WHERE order_id = $1').all(id);
    res.json({ order: { ...order, items } });
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Error al obtener pedido' });
  }
}

// PUT /api/orders/:id/status (admin)
async function updateStatus(req, res) {
  try {
    const { id } = req.params;
    const { status } = req.body;

    const valid = ['pendiente', 'confirmado', 'preparando', 'enviado', 'cobrado', 'cancelado', 'facturado'];
    if (!valid.includes(status)) {
      return res.status(400).json({ error: 'Estado inválido' });
    }

    const order = await db.prepare('SELECT * FROM orders WHERE id = $1').get(id);
    if (!order) {
      return res.status(404).json({ error: 'Pedido no encontrado' });
    }

    // Mismo estado: nada que mover. Devolvemos igual para que el cliente no
    // tenga que tratarlo como error.
    if (order.status === status) {
      return res.json({ message: 'Estado actualizado', order });
    }

    // facturado/cancelado desde facturado se gestionan por flujo de facturación/anulación.
    if (order.status === 'facturado') {
      return res.status(409).json({ error: 'Un pedido facturado no permite cambios manuales de estado' });
    }
    if (status === 'facturado') {
      return res.status(409).json({ error: 'El estado facturado se asigna al emitir la factura del pedido' });
    }

    // Transferencia/legado: el stock se descuenta al crear y se ajusta al cancelar/reabrir.
    // Efectivo: no se descuenta al crear; se descuenta al pasar a "cobrado" y se devuelve
    // si un pedido cobrado se cancela.
    const isEfectivo = order.payment_method === 'efectivo';
    const doDecrement = isEfectivo
      ? (status === 'cobrado' && order.status !== 'cobrado')
      : (order.status === 'cancelado' && status !== 'cancelado');
    const doRestore = isEfectivo
      ? (order.status === 'cobrado' && status === 'cancelado')
      : (status === 'cancelado' && order.status !== 'cancelado');

    const updated = await db.transaction(async (tx) => {
      if (status === 'cobrado' && order.status !== 'cobrado') {
        const open = await getOpenSession(tx);
        if (!open) {
          const err = new Error('No hay una sesión de caja abierta. Abrí la caja para registrar el cobro.');
          err.httpStatus = 409;
          throw err;
        }
        if (isStaleOpenSession(open)) {
          const err = new Error(`Hay una sesión de caja abierta del día ${String(open.session_date).slice(0, 10)}. Debés cerrarla antes de realizar movimientos.`);
          err.httpStatus = 409;
          throw err;
        }
      }
      // Compare-and-swap sobre el estado anterior: dos admins cambiando a la
      // vez sólo uno gana, así el stock se mueve UNA sola vez.
      const claimed = await tx.prepare(
        'UPDATE orders SET status = $1 WHERE id = $2 AND status = $3 RETURNING id'
      ).run(status, id, order.status);

      if (claimed.changes === 0) {
        const err = new Error('La orden cambió de estado mientras la actualizabas; recargá y volvé a intentar');
        err.httpStatus = 409;
        throw err;
      }

      if (doDecrement || doRestore) {
        const items = await tx.prepare(
          "SELECT product_id, quantity FROM order_items WHERE order_id = $1 AND type = 'product' AND product_id IS NOT NULL"
        ).all(id);
        const needed = new Map();
        for (const item of items) {
          const pid = Number(item.product_id);
          const qty = Number(item.quantity || 0);
          needed.set(pid, (needed.get(pid) || 0) + qty);
        }
        const pairs = [...needed.entries()];
        if (pairs.length) {
          const values = pairs.map((_, i) => `($${i * 2 + 1}::int, $${i * 2 + 2}::numeric)`).join(', ');
          if (doRestore) {
            await tx.query(
              `UPDATE products p SET stock = p.stock + v.qty
               FROM (VALUES ${values}) AS v(id, qty) WHERE p.id = v.id`,
              pairs.flat()
            );
          } else {
            const ids = pairs.map(([pid]) => pid).sort((a, b) => a - b);
            const locked = await tx.query(
              'SELECT id, stock FROM products WHERE id = ANY($1::int[]) ORDER BY id FOR UPDATE',
              [ids]
            );
            const byId = new Map(locked.rows.map((r) => [Number(r.id), Number(r.stock)]));
            if (pairs.some(([pid, qty]) => (byId.get(pid) ?? -1) < qty)) {
              const err = new Error(isEfectivo
                ? 'No hay stock suficiente para entregar este pedido'
                : 'No hay stock suficiente para reabrir este pedido: otro pedido ya reservó esas unidades');
              err.httpStatus = 409;
              throw err;
            }
            await tx.query(
              `UPDATE products p SET stock = p.stock - v.qty
               FROM (VALUES ${values}) AS v(id, qty)
               WHERE p.id = v.id AND p.stock >= v.qty`,
              pairs.flat()
            );
          }
        }
      }

      const updatedOrder = await tx.prepare('SELECT * FROM orders WHERE id = $1').get(id);
      await syncOrderCashMovement(tx, updatedOrder, { created_by: req.user?.id || null });
      return updatedOrder;
    });

    res.json({ message: 'Estado actualizado', order: updated });
  } catch (error) {
    console.error(error);
    // Igual que create(): los errores de negocio que lanzamos nosotros no
    // traen `code` de Postgres, así que su mensaje se puede devolver.
    if (!error.code && error.httpStatus) {
      return res.status(error.httpStatus).json({ error: error.message });
    }
    if (!error.code && error.message) {
      return res.status(400).json({ error: error.message });
    }
    res.status(500).json({ error: 'Error al actualizar estado' });
  }
}

// GET /api/orders/pending-count (admin) - contador para notificaciones navbar
async function getPendingCount(req, res) {
  try {
    // Mismo criterio que el resumen: pendientes = pendiente, confirmado, preparando
    const row = await db.prepare(`
      SELECT COUNT(*)::int AS count
      FROM orders
      WHERE status IN ('pendiente', 'confirmado', 'preparando')
    `).get();
    res.json({ count: row?.count || 0 });
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Error al obtener pedidos pendientes' });
  }
}

// POST /api/orders/:id/void-invoice (admin) - anula factura vinculada al pedido facturado
async function voidLinkedInvoice(req, res) {
  try {
    const orderId = Number(req.params.id);
    const reason = (req.body?.reason || '').trim();
    const result = await db.transaction(async (tx) => {
      const order = await tx.prepare('SELECT * FROM orders WHERE id = $1 FOR UPDATE').get(orderId);
      if (!order) { const e = new Error('Pedido no encontrado'); e.httpStatus = 404; throw e; }
      if (order.status !== 'facturado') {
        const e = new Error('Solo se puede anular la factura desde un pedido en estado facturado');
        e.httpStatus = 409; throw e;
      }

      const invoice = await tx.prepare(`
        SELECT * FROM invoices
        WHERE order_id = $1 AND status = 'emitida'
        ORDER BY id DESC LIMIT 1
        FOR UPDATE
      `).get(orderId);
      if (!invoice) {
        const e = new Error('No se encontró una factura emitida vinculada a este pedido');
        e.httpStatus = 404; throw e;
      }

      // Movimiento de caja original del pedido (creado al cobrar)
      const originalMovement = await tx.prepare(`
        SELECT * FROM cash_movements
        WHERE movement_type = 'ingreso' AND origin_type = 'pedido' AND origin_id = $1 AND status <> 'anulado'
        ORDER BY id DESC LIMIT 1
        FOR UPDATE
      `).get(orderId);

      let cashAction = 'none';
      let compensatingMovement = null;

      if (originalMovement) {
        const originalSession = originalMovement.cash_session_id
          ? await tx.prepare('SELECT * FROM cash_sessions WHERE id = $1').get(originalMovement.cash_session_id)
          : null;
        const sameDayOpen = originalSession && originalSession.status === 'abierta';

        if (sameDayOpen) {
          await voidMovementByOrigin(tx, 'pedido', orderId, {
            reason: reason || `Anulación factura pedido ${order.order_number || orderId}`,
            voided_by: req.user?.id || null,
          });
          cashAction = 'voided_original';
        } else {
          const todayOpen = await getOpenSession(tx);
          if (!todayOpen || isStaleOpenSession(todayOpen)) {
            const e = new Error('Abrí caja para registrar el egreso compensatorio antes de anular esta factura.');
            e.httpStatus = 409; throw e;
          }
          // egreso compensatorio en caja de hoy
          const cat = await tx.prepare("SELECT id FROM cash_categories WHERE lower(btrim(name)) = 'otros' AND is_active = true ORDER BY id LIMIT 1").get()
            || await tx.prepare('SELECT id FROM cash_categories WHERE is_active = true ORDER BY id LIMIT 1').get();
          if (!cat) { const e = new Error('No hay categoría de egreso disponible para el egreso compensatorio'); e.httpStatus = 400; throw e; }

          const pm = ['efectivo', 'transferencia', 'otro'].includes(originalMovement.payment_method)
            ? originalMovement.payment_method : 'efectivo';
          const cobradoDate = String(originalMovement.movement_date || order.created_at || '').slice(0, 10);
          const concept = `Anulación pedido ${order.order_number || orderId} (cobrado el ${cobradoDate || 'fecha original'})`;
          const todayYmd = (() => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`; })();
          const amount = Math.round((Number(originalMovement.amount || 0) + Number.EPSILON) * 100) / 100;
          const ins = await tx.prepare(`
            INSERT INTO cash_movements (
              movement_type, origin_type, origin_id, cash_session_id, movement_date, amount, status,
              payment_method, description, category_id, reference, notes, created_by
            ) VALUES ('egreso','egreso_manual',NULL,$1,$2,$3,'registrado',$4,$5,$6,$7,$8,$9)
            RETURNING *
          `).run(todayOpen.id, todayYmd, amount, pm, concept, cat.id, order.order_number || String(orderId), reason || null, req.user?.id || null);
          compensatingMovement = ins.rows ? ins.rows[0] : null;

          // marcar original como anulado/compensado (no recalcula sesiones cerradas)
          await tx.prepare(`
            UPDATE cash_movements
            SET status = 'anulado', voided_at = now(), voided_by = $1, void_reason = $2, accredited_at = NULL, accredited_by = NULL
            WHERE id = $3
          `).run(req.user?.id || null, `Compensado por egreso ${compensatingMovement?.id || ''} en caja ${todayYmd}`, originalMovement.id);
          cashAction = 'compensated';
        }
      }

      // Anular factura (sin tocar caja/stock por el flag; nosotros manejamos stock/caja del pedido)
      await tx.prepare(`
        UPDATE invoices SET status = 'anulada', voided_at = now(), void_reason = $1, voided_by = $2
        WHERE id = $3
      `).run(reason || `Anulación desde pedido ${order.order_number || orderId}`, req.user?.id || null, invoice.id);
      await restoreRepairsStatusIfLinked(tx, { id: invoice.id });

      // Reponer stock del pedido (se descontó al cobrar)
      const items = await tx.prepare(
        "SELECT product_id, quantity FROM order_items WHERE order_id = $1 AND type = 'product' AND product_id IS NOT NULL"
      ).all(orderId);
      const needed = new Map();
      for (const item of items) {
        const pid = Number(item.product_id);
        needed.set(pid, (needed.get(pid) || 0) + Number(item.quantity || 0));
      }
      const pairs = [...needed.entries()];
      if (pairs.length) {
        const values = pairs.map((_, i) => `($${i * 2 + 1}::int, $${i * 2 + 2}::numeric)`).join(', ');
        await tx.query(
          `UPDATE products p SET stock = p.stock + v.qty
           FROM (VALUES ${values}) AS v(id, qty) WHERE p.id = v.id`,
          pairs.flat()
        );
      }

      // Pedido a cancelado
      const updatedOrder = await tx.prepare(
        "UPDATE orders SET status = 'cancelado' WHERE id = $1 RETURNING *"
      ).get(orderId);

      return { order: updatedOrder, invoiceId: invoice.id, cashAction, compensatingMovementId: compensatingMovement?.id || null };
    });

    res.json({ message: 'Factura anulada y pedido cancelado', ...result });
  } catch (error) {
    console.error(error);
    if (error.httpStatus) return res.status(error.httpStatus).json({ error: error.message });
    res.status(500).json({ error: 'Error al anular factura del pedido' });
  }
}

module.exports = { create, getAll, getOne, updateStatus, getPendingCount, voidLinkedInvoice };
