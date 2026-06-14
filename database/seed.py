import datetime
from passlib.context import CryptContext
from database.connection import engine, SessionLocal, Base
from database.models import User, Order, OrderLine, ValidationResult, Document, AuditLog

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.query(User).count() > 0:
        db.close()
        return

    # ── Users ──
    users = [
        User(username="admin", password_hash=pwd_context.hash("admin123"), full_name="System Administrator", email="admin@3dsystems.com", role="admin", region="AMS"),
        User(username="jthompson", password_hash=pwd_context.hash("pass123"), full_name="James Thompson", email="jthompson@3dsystems.com", role="leadership", region="AMS"),
        User(username="smartinez", password_hash=pwd_context.hash("pass123"), full_name="Sarah Martinez", email="smartinez@3dsystems.com", role="leadership", region="EMEA"),
        User(username="mwilson", password_hash=pwd_context.hash("pass123"), full_name="Michael Wilson", email="mwilson@3dsystems.com", role="om_processor", region="AMS"),
        User(username="akim", password_hash=pwd_context.hash("pass123"), full_name="Angela Kim", email="akim@3dsystems.com", role="om_processor", region="APAC"),
        User(username="rjones", password_hash=pwd_context.hash("pass123"), full_name="Robert Jones", email="rjones@3dsystems.com", role="reviewer", region="AMS"),
        User(username="lchen", password_hash=pwd_context.hash("pass123"), full_name="Lisa Chen", email="lchen@3dsystems.com", role="contracts_admin", region="AMS"),
        User(username="dmueller", password_hash=pwd_context.hash("pass123"), full_name="David Mueller", email="dmueller@3dsystems.com", role="om_processor", region="EMEA"),
    ]
    db.add_all(users)
    db.flush()

    # ── Orders with Lines and Validations ──
    now = datetime.datetime.utcnow()
    orders_data = [
        # --- Materials Orders ---
        {
            "order": Order(
                sales_order_number="SO-2026-0401", order_type="Materials",
                customer_name="Indicate Technologies Inc.", customer_number="51550",
                po_number="515506", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="Net 30", incoterms="FCA",
                shipping_address="2065 Martin Ave, Suite #103, Santa Clara, CA 95050",
                billing_address="2065 Martin Ave, Suite #103, Santa Clara, CA 95050",
                freight_terms="Prepaid Add", warehouse="INC", shipping_method="FedEx Ground",
                shipment_priority="Standard", subtotal=378.40, tax_amount=0.0, total_amount=378.40,
                status="Booked", validation_score=100.0, salesperson="Tom Bradley",
                created_by="mwilson", reviewed_by="rjones", region="AMS",
                po_receipt_date=now - datetime.timedelta(days=29),
                created_at=now - datetime.timedelta(days=29),
            ),
            "lines": [
                OrderLine(line_number=1, sku="24218-915", description="VisiJet M2R-CL Plastic Material - Clear 1.5kg", quantity=1, unit_price=378.40, line_total=378.40, line_type="Standard", shipping_date=now - datetime.timedelta(days=27)),
            ],
            "validation_status": "Pass",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0412", order_type="Materials",
                customer_name="ProtoLabs Inc.", customer_number="38920",
                po_number="PL-88421", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="Net 30", incoterms="FCA",
                shipping_address="5540 Pioneer Creek Dr, Maple Plain, MN 55359",
                billing_address="5540 Pioneer Creek Dr, Maple Plain, MN 55359",
                freight_terms="Prepaid Add", warehouse="INC", shipping_method="FedEx Air 2nd Day",
                shipment_priority="High", subtotal=4536.00, tax_amount=340.20, total_amount=4876.20,
                status="Booked", validation_score=100.0, salesperson="Karen White",
                created_by="mwilson", reviewed_by="rjones", region="AMS",
                po_receipt_date=now - datetime.timedelta(days=18),
                created_at=now - datetime.timedelta(days=18),
            ),
            "lines": [
                OrderLine(line_number=1, sku="24218-915", description="VisiJet M2R-CL Clear 1.5kg", quantity=6, unit_price=378.40, line_total=2270.40, line_type="Standard", shipping_date=now - datetime.timedelta(days=16)),
                OrderLine(line_number=2, sku="24218-920", description="VisiJet M2R-WT White 1.5kg", quantity=4, unit_price=378.40, line_total=1513.60, line_type="Standard", shipping_date=now - datetime.timedelta(days=16)),
                OrderLine(line_number=3, sku="24218-930", description="VisiJet M2R-BK Black 1.5kg", quantity=2, unit_price=376.00, line_total=752.00, line_type="Standard", shipping_date=now - datetime.timedelta(days=16)),
            ],
            "validation_status": "Pass",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0425", order_type="Materials",
                customer_name="Renault SAS", customer_number="62140",
                po_number="RN-2026-4410", legal_entity="3D Systems GMBH", currency="EUR",
                price_list="CorpEMEA", payment_terms="Net 60", incoterms="DDP",
                shipping_address="1 Avenue du Golf, Guyancourt 78280, France",
                billing_address="13-15 Quai Alphonse Le Gallo, Boulogne-Billancourt, France",
                freight_terms="3D Prepaid", warehouse="EDC", shipping_method="DHL Express",
                shipment_priority="Standard", subtotal=12450.00, tax_amount=2490.00, total_amount=14940.00,
                status="Pending Validation", validation_score=0.0, salesperson="Pierre Dupont",
                created_by="dmueller", region="EMEA",
                po_receipt_date=now - datetime.timedelta(days=5),
                created_at=now - datetime.timedelta(days=5),
            ),
            "lines": [
                OrderLine(line_number=1, sku="3DXX-MAT-100", description="DMP Flex 350 Titanium Powder 10kg", quantity=2, unit_price=4500.00, discount_percent=10, line_total=8100.00, line_type="Standard"),
                OrderLine(line_number=2, sku="3DXX-MAT-105", description="LaserForm Ti Gr23 5kg", quantity=1, unit_price=4350.00, line_total=4350.00, line_type="Standard"),
            ],
            "validation_status": "Pending",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0430", order_type="Materials",
                customer_name="NextDent BV", customer_number="71200",
                po_number="ND-2026-0088", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="Net 30", incoterms="FCA",
                shipping_address="Centurionbaan 190, Soesterberg, Netherlands",
                billing_address="Centurionbaan 190, Soesterberg, Netherlands",
                freight_terms="Collect", warehouse="EDC", shipping_method="UPS Ground",
                shipment_priority="Standard", subtotal=6720.00, tax_amount=0.0, total_amount=6720.00,
                status="Failed", validation_score=45.0, salesperson="Jan de Vries",
                created_by="dmueller", region="EMEA",
                po_receipt_date=now - datetime.timedelta(days=3),
                created_at=now - datetime.timedelta(days=3),
            ),
            "lines": [
                OrderLine(line_number=1, sku="ND-5012", description="NextDent Ortho Rigid 1kg", quantity=20, unit_price=210.00, discount_percent=27, line_total=3066.00, line_type="Standard"),
                OrderLine(line_number=2, sku="ND-5020", description="NextDent SG 1kg", quantity=15, unit_price=243.60, line_total=3654.00, line_type="Standard"),
            ],
            "validation_status": "Fail",
        },
        # --- Spares Orders ---
        {
            "order": Order(
                sales_order_number="SO-2026-0213", order_type="Spares",
                customer_name="B&J Specialty Inc.", customer_number="44157",
                po_number="50513", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="Net 30", incoterms="FCA",
                shipping_address="7919 N 100 E, Wawaka, IN 46794",
                billing_address="7919 N 100 E, Wawaka, IN 46794",
                freight_terms="Prepaid Add", warehouse="INC", shipping_method="FEDEX-Ground",
                shipment_priority="Standard", subtotal=37585.00, tax_amount=0.0, total_amount=37585.00,
                status="Booked", validation_score=100.0, salesperson="Rebecca Torres",
                created_by="mwilson", reviewed_by="rjones", region="AMS",
                po_receipt_date=now - datetime.timedelta(days=77),
                created_at=now - datetime.timedelta(days=77),
            ),
            "lines": [
                OrderLine(line_number=1, sku="80-1577", description="ProX DMP 300 Linos Scanner Head REPAIR SET", quantity=1, unit_price=25650.00, line_total=25650.00, line_type="Standard"),
                OrderLine(line_number=2, sku="3D LABOR STD", description="3D Labor Item - Standard", quantity=32, unit_price=280.00, line_total=8960.00, line_type="Bill Only"),
                OrderLine(line_number=3, sku="3D TRAVEL TIME", description="3D Travel Time", quantity=8, unit_price=130.00, line_total=1040.00, line_type="Bill Only"),
                OrderLine(line_number=4, sku="3D PER DIEM", description="3D Per Diem", quantity=5, unit_price=90.00, line_total=450.00, line_type="Bill Only"),
                OrderLine(line_number=5, sku="3D AIRFARE", description="3D Airfare", quantity=1, unit_price=550.00, line_total=550.00, line_type="Bill Only"),
                OrderLine(line_number=6, sku="3D HOTEL", description="3D Hotel", quantity=4, unit_price=165.00, line_total=660.00, line_type="Bill Only"),
                OrderLine(line_number=7, sku="3D CAR RENTAL", description="3D Car Rental", quantity=5, unit_price=55.00, line_total=275.00, line_type="Bill Only"),
            ],
            "validation_status": "Pass",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0320", order_type="Spares",
                customer_name="Siemens Energy AG", customer_number="55890",
                po_number="SE-PO-99210", legal_entity="3D Systems GMBH", currency="EUR",
                price_list="CorpEMEA", payment_terms="Net 60", incoterms="DAP",
                shipping_address="Huttenstrasse 12, Berlin 10553, Germany",
                billing_address="Werner-von-Siemens-Str. 1, Munich 80333, Germany",
                freight_terms="Prepaid Add", warehouse="EDC", shipping_method="DHL Express",
                shipment_priority="High", subtotal=18200.00, tax_amount=3458.00, total_amount=21658.00,
                status="Validated", validation_score=95.0, salesperson="Hans Weber",
                created_by="dmueller", reviewed_by="rjones", region="EMEA",
                po_receipt_date=now - datetime.timedelta(days=41),
                created_at=now - datetime.timedelta(days=41),
            ),
            "lines": [
                OrderLine(line_number=1, sku="80-2210", description="DMP Flex 350 Recoater Blade Assembly", quantity=2, unit_price=3200.00, line_total=6400.00, line_type="Standard"),
                OrderLine(line_number=2, sku="80-2215", description="DMP Flex 350 Laser Window", quantity=4, unit_price=1850.00, line_total=7400.00, line_type="Standard"),
                OrderLine(line_number=3, sku="80-2220", description="DMP Build Platform 275x275", quantity=1, unit_price=4400.00, line_total=4400.00, line_type="Standard"),
            ],
            "validation_status": "Pass",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0415", order_type="Spares",
                customer_name="Stryker Corporation", customer_number="48300",
                po_number="STK-826401", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="Net 30", incoterms="FCA",
                shipping_address="2825 Airview Blvd, Kalamazoo, MI 49002",
                billing_address="2825 Airview Blvd, Kalamazoo, MI 49002",
                freight_terms="Collect", warehouse="INC", shipping_method="FedEx Overnight",
                shipment_priority="High", subtotal=8950.00, tax_amount=0, total_amount=8950.00,
                status="Pending Validation", validation_score=0.0,
                created_by="mwilson", region="AMS",
                po_receipt_date=now - datetime.timedelta(days=2),
                created_at=now - datetime.timedelta(days=2),
            ),
            "lines": [
                OrderLine(line_number=1, sku="80-3050", description="ProJet MJP 2500 Print Head Assembly", quantity=1, unit_price=7200.00, line_total=7200.00, line_type="Standard"),
                OrderLine(line_number=2, sku="80-3055", description="MJP 2500 UV Lamp Module", quantity=1, unit_price=1750.00, line_total=1750.00, line_type="Standard"),
            ],
            "validation_status": "Pending",
        },
        # --- Service/Contract Orders ---
        {
            "order": Order(
                sales_order_number="SO-2026-0423", order_type="Services",
                customer_name="Berry Plastics Design Center", customer_number="52093",
                po_number="BPC0000001100011", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="Net 30", incoterms="FCA",
                shipping_address="101 Oakley St, Evansville, IN 47710",
                billing_address="PO Box 959, Evansville, IN 47706-0959",
                freight_terms="N/A", warehouse="N/A",
                subtotal=23220.00, tax_amount=0.0, total_amount=23220.00,
                status="Booked", validation_score=100.0, salesperson="Andrew Bunner",
                created_by="lchen", reviewed_by="rjones", region="AMS",
                po_receipt_date=now - datetime.timedelta(days=7),
                created_at=now - datetime.timedelta(days=7),
            ),
            "lines": [
                OrderLine(line_number=1, sku="SVCP PJ6000EX", description="ProJet 6000 - 3D Elite Service Plan", quantity=1, unit_price=23220.00, line_total=23220.00, line_type="Service",
                          accounting_rule="3D 12-Month", service_start_date=datetime.datetime(2026, 5, 5), service_end_date=datetime.datetime(2027, 5, 4), service_duration=1, service_period="Year"),
            ],
            "validation_status": "Pass",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0310", order_type="Services",
                customer_name="General Motors", customer_number="41500",
                po_number="GM-SVS-2026-1120", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="Net 30", incoterms="FCA",
                shipping_address="30001 Van Dyke Ave, Warren, MI 48090",
                billing_address="300 Renaissance Center, Detroit, MI 48265",
                freight_terms="N/A", warehouse="N/A",
                subtotal=156000.00, tax_amount=0.0, total_amount=156000.00,
                status="Booked", validation_score=100.0, salesperson="Mike Reynolds",
                created_by="lchen", reviewed_by="rjones", region="AMS",
                po_receipt_date=now - datetime.timedelta(days=51),
                created_at=now - datetime.timedelta(days=51),
            ),
            "lines": [
                OrderLine(line_number=1, sku="SVCP-DMP350-EX", description="DMP Flex 350 - Elite Service Plan (Unit 1)", quantity=1, unit_price=52000.00, line_total=52000.00, line_type="Service",
                          accounting_rule="3D 12-Month", service_start_date=datetime.datetime(2026, 4, 1), service_end_date=datetime.datetime(2027, 3, 31), service_duration=1, service_period="Year"),
                OrderLine(line_number=2, sku="SVCP-DMP350-EX", description="DMP Flex 350 - Elite Service Plan (Unit 2)", quantity=1, unit_price=52000.00, line_total=52000.00, line_type="Service",
                          accounting_rule="3D 12-Month", service_start_date=datetime.datetime(2026, 4, 1), service_end_date=datetime.datetime(2027, 3, 31), service_duration=1, service_period="Year"),
                OrderLine(line_number=3, sku="SVCP-DMP350-EX", description="DMP Flex 350 - Elite Service Plan (Unit 3)", quantity=1, unit_price=52000.00, line_total=52000.00, line_type="Service",
                          accounting_rule="3D 12-Month", service_start_date=datetime.datetime(2026, 4, 1), service_end_date=datetime.datetime(2027, 3, 31), service_duration=1, service_period="Year"),
            ],
            "validation_status": "Pass",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0428", order_type="Services",
                customer_name="Medtronic PLC", customer_number="49100",
                po_number="MDT-SVC-0055", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="Net 45", incoterms="FCA",
                shipping_address="710 Medtronic Pkwy, Minneapolis, MN 55432",
                billing_address="710 Medtronic Pkwy, Minneapolis, MN 55432",
                freight_terms="N/A", warehouse="N/A",
                subtotal=38500.00, tax_amount=0.0, total_amount=38500.00,
                status="Pending Validation", validation_score=0.0,
                created_by="lchen", region="AMS",
                po_receipt_date=now - datetime.timedelta(days=2),
                created_at=now - datetime.timedelta(days=2),
            ),
            "lines": [
                OrderLine(line_number=1, sku="SVCP-PJ2500-PR", description="ProJet MJP 2500 - Premier Service Plan", quantity=1, unit_price=18500.00, line_total=18500.00, line_type="Service",
                          accounting_rule="3D 24-Month", service_start_date=datetime.datetime(2026, 6, 1), service_end_date=datetime.datetime(2028, 5, 31), service_duration=2, service_period="Year"),
                OrderLine(line_number=2, sku="SVCP-FIG4-ST", description="Figure 4 - Standard Service Plan", quantity=1, unit_price=12000.00, line_total=12000.00, line_type="Service",
                          accounting_rule="3D 12-Month", service_start_date=datetime.datetime(2026, 6, 1), service_end_date=datetime.datetime(2027, 5, 31), service_duration=1, service_period="Year"),
                OrderLine(line_number=3, sku="MAINT-2YR-PJ2500", description="2nd Year Maintenance - ProJet 2500", quantity=1, unit_price=8000.00, line_total=8000.00, line_type="Service",
                          accounting_rule="3D 12-Month", service_start_date=datetime.datetime(2027, 6, 1), service_end_date=datetime.datetime(2028, 5, 31), service_duration=1, service_period="Year"),
            ],
            "validation_status": "Pending",
        },
        # --- Additional orders for dashboard metrics variety ---
        {
            "order": Order(
                sales_order_number="SO-2026-0205", order_type="Materials",
                customer_name="Toyota Motor Corp", customer_number="63100",
                po_number="TMC-JP-8821", legal_entity="3D Systems Japan", currency="JPY",
                price_list="CorpJP", payment_terms="Net 30", incoterms="DDP",
                shipping_address="1 Toyota-Cho, Toyota City, Aichi, Japan",
                billing_address="1 Toyota-Cho, Toyota City, Aichi, Japan",
                freight_terms="3D Prepaid", warehouse="SUI", shipping_method="DHL",
                shipment_priority="Standard", subtotal=2850000.0, tax_amount=285000.0, total_amount=3135000.0,
                status="Booked", validation_score=100.0, salesperson="Yuki Tanaka",
                created_by="akim", reviewed_by="rjones", region="APAC",
                po_receipt_date=now - datetime.timedelta(days=84),
                created_at=now - datetime.timedelta(days=84),
            ),
            "lines": [
                OrderLine(line_number=1, sku="SLS-NYL-12", description="DuraForm ProX PA Nylon 12, 30kg", quantity=5, unit_price=570000.0, line_total=2850000.0, line_type="Standard"),
            ],
            "validation_status": "Pass",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0228", order_type="Spares",
                customer_name="Lockheed Martin", customer_number="42000",
                po_number="LM-FW-2026-330", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="Net 30", incoterms="FCA",
                shipping_address="100 Lockheed Way, Palmdale, CA 93599",
                billing_address="6801 Rockledge Dr, Bethesda, MD 20817",
                end_user_address="100 Lockheed Way, Palmdale, CA 93599",
                freight_terms="Prepaid Add", warehouse="INC", shipping_method="FedEx Overnight",
                shipment_priority="High", subtotal=44200.00, tax_amount=0.0, total_amount=44200.00,
                status="Booked", validation_score=98.0, salesperson="David Clark",
                created_by="mwilson", reviewed_by="rjones", region="AMS",
                po_receipt_date=now - datetime.timedelta(days=61),
                created_at=now - datetime.timedelta(days=61),
            ),
            "lines": [
                OrderLine(line_number=1, sku="80-4100", description="DMP Factory 500 Laser Assembly", quantity=1, unit_price=38500.00, line_total=38500.00, line_type="Standard"),
                OrderLine(line_number=2, sku="80-4105", description="DMP 500 Gas Flow Sensor Kit", quantity=2, unit_price=2850.00, line_total=5700.00, line_type="Standard"),
            ],
            "validation_status": "Pass",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0418", order_type="Materials",
                customer_name="Align Technology", customer_number="46800",
                po_number="ALGN-MAT-5590", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="Net 30", incoterms="FCA",
                shipping_address="410 N Scottsdale Rd, Tempe, AZ 85281",
                billing_address="410 N Scottsdale Rd, Tempe, AZ 85281",
                freight_terms="Prepaid Add", warehouse="INC", shipping_method="FedEx Ground",
                shipment_priority="Standard", subtotal=28350.00, tax_amount=2126.25, total_amount=30476.25,
                status="Rejected", validation_score=30.0, salesperson="Nancy Liu",
                created_by="mwilson", reviewed_by="rjones", region="AMS",
                po_receipt_date=now - datetime.timedelta(days=12),
                created_at=now - datetime.timedelta(days=12),
            ),
            "lines": [
                OrderLine(line_number=1, sku="ND-6010", description="NextDent Model 2.0 1kg", quantity=50, unit_price=189.00, discount_percent=40, line_total=5670.00, line_type="Standard"),
                OrderLine(line_number=2, sku="ND-6020", description="NextDent Ortho IBT 1kg", quantity=30, unit_price=210.00, discount_percent=40, line_total=3780.00, line_type="Standard"),
                OrderLine(line_number=3, sku="ND-6030", description="NextDent SG 1kg", quantity=80, unit_price=236.25, line_total=18900.00, line_type="Standard"),
            ],
            "validation_status": "Fail",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0420", order_type="Spares",
                customer_name="Raytheon Technologies", customer_number="43500",
                po_number="RTX-SP-2026-0102", legal_entity="3D Systems, Inc.", currency="USD",
                price_list="CorpUS", payment_terms="CIA", incoterms="FCA",
                shipping_address="1 Raytheon Way, Tewksbury, MA 01876",
                billing_address="870 Winter St, Waltham, MA 02451",
                freight_terms="Prepaid Add", warehouse="INC", shipping_method="FedEx Air 2nd Day",
                shipment_priority="Standard", subtotal=15600.00, tax_amount=0, total_amount=15600.00,
                status="Draft", validation_score=0.0,
                created_by="mwilson", region="AMS",
                po_receipt_date=now - datetime.timedelta(days=1),
                created_at=now - datetime.timedelta(days=1),
            ),
            "lines": [
                OrderLine(line_number=1, sku="80-5500", description="SLA 750 Vat Assembly", quantity=1, unit_price=9800.00, line_total=9800.00, line_type="Standard"),
                OrderLine(line_number=2, sku="80-5510", description="SLA 750 Wiper Blade Kit (10-pack)", quantity=2, unit_price=2900.00, line_total=5800.00, line_type="Standard"),
            ],
            "validation_status": "Pending",
        },
        {
            "order": Order(
                sales_order_number="SO-2026-0422", order_type="Services",
                customer_name="BMW Group", customer_number="60300",
                po_number="BMW-SVC-2026-DE-44", legal_entity="3D Systems GMBH", currency="EUR",
                price_list="CorpEMEA", payment_terms="Net 30", incoterms="DDP",
                shipping_address="Petuelring 130, Munich 80788, Germany",
                billing_address="Petuelring 130, Munich 80788, Germany",
                freight_terms="N/A", warehouse="N/A",
                subtotal=89000.00, tax_amount=16910.00, total_amount=105910.00,
                status="Validated", validation_score=96.0, salesperson="Franz Becker",
                created_by="dmueller", reviewed_by="rjones", region="EMEA",
                po_receipt_date=now - datetime.timedelta(days=8),
                created_at=now - datetime.timedelta(days=8),
            ),
            "lines": [
                OrderLine(line_number=1, sku="SVCP-SLS6100-EX", description="SLS 6100 - Elite Service Plan", quantity=1, unit_price=45000.00, line_total=45000.00, line_type="Service",
                          accounting_rule="3D 12-Month", service_start_date=datetime.datetime(2026, 5, 1), service_end_date=datetime.datetime(2027, 4, 30), service_duration=1, service_period="Year"),
                OrderLine(line_number=2, sku="SVCP-DMP500-PR", description="DMP Factory 500 - Premier Service Plan", quantity=1, unit_price=44000.00, line_total=44000.00, line_type="Service",
                          accounting_rule="3D 12-Month", service_start_date=datetime.datetime(2026, 5, 1), service_end_date=datetime.datetime(2027, 4, 30), service_duration=1, service_period="Year"),
            ],
            "validation_status": "Pass",
        },
    ]

    for od in orders_data:
        order = od["order"]
        db.add(order)
        db.flush()

        for line in od["lines"]:
            line.order_id = order.id
            db.add(line)

        # Generate validation results for completed orders
        if od["validation_status"] != "Pending":
            _generate_validations(db, order, od["validation_status"])

        db.add(AuditLog(order_id=order.id, action="Order Created", details=f"Order {order.sales_order_number} created", performed_by=order.created_by, performed_at=order.created_at))
        if order.status in ("Booked", "Validated"):
            db.add(AuditLog(order_id=order.id, action="Validation Passed", details="All CBC checks passed", performed_by="system", performed_at=order.created_at + datetime.timedelta(hours=2)))
        if order.status == "Booked":
            db.add(AuditLog(order_id=order.id, action="Order Booked", details=f"Reviewed by {order.reviewed_by}", performed_by=order.reviewed_by, performed_at=order.created_at + datetime.timedelta(hours=4)))

    db.commit()
    db.close()


CBC_CHECKS = {
    "Preliminary": [
        ("Legal Entity", "PO vendor matches correct 3D Systems legal entity"),
        ("Terms & Conditions", "Customer acknowledges 3DS Ts&Cs"),
        ("Payment Terms", "Payment terms match Oracle/customer master"),
        ("Incoterms", "Incoterms reflect 3DS global standard or approved exception"),
    ],
    "Header": [
        ("Customer Number", "Account number matches customer billing address"),
        ("Order Entry Type", "Correct type based on Oracle suite and SKU"),
        ("PO Number", "Source document ID captured"),
        ("Currency", "Currency matches source document"),
        ("Shipping Address", "Oracle entry matches source documents"),
        ("Billing Address", "Oracle entry matches source documents"),
        ("Invoice Dispatch", "Method and details entered correctly"),
        ("Warehouse", "Correct shipping location for items"),
        ("Shipping Method", "Customer preferred carrier entered"),
        ("Freight Terms", "Correct freight terms applied"),
    ],
    "Line": [
        ("SKU Verification", "Ordered item/SKU matches source documents"),
        ("Quantity Match", "Quantity matches source documents"),
        ("Unit Price", "Selling price matches approved price"),
        ("Discount Approval", "All discounts properly approved per DOA"),
        ("Tax Codes", "Applicable taxes/codes applied"),
        ("Fulfillment Sets", "Freight line fulfillment sets properly configured"),
    ],
    "Subtotal": [
        ("Subtotal Match", "Oracle subtotal matches all source documents"),
    ],
    "Final": [
        ("Booking Packet", "All required documents included (SOA, PO, Quote, approvals)"),
    ],
}


def _generate_validations(db, order, overall_status):
    import random
    for category, checks in CBC_CHECKS.items():
        for check_name, check_desc in checks:
            if overall_status == "Pass":
                status = "Pass"
                explanation = "Verified — matches source documents."
            else:
                status = random.choice(["Pass", "Pass", "Fail", "Warning"])
                if status == "Fail":
                    explanation = "Mismatch detected. Requires clarification letter or revised PO."
                elif status == "Warning":
                    explanation = "Minor discrepancy noted. Review recommended."
                else:
                    explanation = "Verified — matches source documents."
            db.add(ValidationResult(
                order_id=order.id, check_category=category,
                check_name=check_name, check_description=check_desc,
                status=status, explanation=explanation,
                validated_by="system", validated_at=order.created_at + datetime.timedelta(hours=1),
            ))


if __name__ == "__main__":
    seed_database()
    print("Database seeded successfully.")
