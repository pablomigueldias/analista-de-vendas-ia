CREATE OR REPLACE VIEW pedidos    AS FROM 'data/olist_orders_dataset.csv';
CREATE OR REPLACE VIEW itens      AS FROM 'data/olist_order_items_dataset.csv';
CREATE OR REPLACE VIEW pagamentos AS FROM 'data/olist_order_payments_dataset.csv';
CREATE OR REPLACE VIEW clientes   AS FROM 'data/olist_customers_dataset.csv';
CREATE OR REPLACE VIEW produtos   AS FROM 'data/olist_products_dataset.csv';
CREATE OR REPLACE VIEW avaliacoes AS FROM 'data/olist_order_reviews_dataset.csv';

-- Uma linha por item vendido. Cancelados e indisponíveis ficam de fora.
CREATE OR REPLACE VIEW vendas AS
SELECT
    i.order_id AS pedido_id,
    c.customer_unique_id AS cliente_id,
    p.order_purchase_timestamp AS data_compra,
    strftime(p.order_purchase_timestamp, '%Y-%m') AS mes,
    c.customer_state AS estado,
    COALESCE(pr.product_category_name, 'sem_categoria') AS categoria,
    i.price AS preco,
    i.freight_value AS frete
FROM itens AS i
JOIN pedidos AS p ON p.order_id = i.order_id
JOIN clientes AS c ON c.customer_id = p.customer_id
LEFT JOIN produtos AS pr ON pr.product_id = i.product_id
WHERE p.order_status NOT IN ('canceled', 'unavailable');