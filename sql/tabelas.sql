CREATE OR REPLACE VIEW pedidos    AS FROM 'data/olist_orders_dataset.csv';
CREATE OR REPLACE VIEW itens      AS FROM 'data/olist_order_items_dataset.csv';
CREATE OR REPLACE VIEW pagamentos AS FROM 'data/olist_order_payments_dataset.csv';
CREATE OR REPLACE VIEW clientes   AS FROM 'data/olist_customers_dataset.csv';
CREATE OR REPLACE VIEW produtos   AS FROM 'data/olist_products_dataset.csv';
CREATE OR REPLACE VIEW avaliacoes AS FROM 'data/olist_order_reviews_dataset.csv';