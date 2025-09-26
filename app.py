import streamlit as st
from datetime import datetime
import time, json, hashlib, pandas as pd

# ------------------ Blockchain Classes ------------------ #
class Transaction:
    def __init__(self, product_id, role, actor, contact, customer_id, location, details, timestamp=None):
        self.product_id = product_id
        self.role = role
        self.actor = actor
        self.contact = contact
        self.customer_id = customer_id
        self.location = location
        self.details = details
        self.timestamp = timestamp if timestamp else time.time()

    def to_dict(self):
        return {
            "product_id": self.product_id,
            "role": self.role,
            "actor": self.actor,
            "contact": self.contact,
            "customer_id": self.customer_id,
            "location": self.location,
            "details": self.details,
            "timestamp": self.timestamp
        }

class Block:
    def __init__(self, index, transactions, previous_hash, nonce=0, timestamp=None):
        self.index = index
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.timestamp = timestamp if timestamp else time.time()
        self.hash = self.compute_hash()

    def compute_hash(self):
        block_string = json.dumps({
            "index": self.index,
            "transactions": [t.to_dict() for t in self.transactions],
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "timestamp": self.timestamp
        }, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    def to_dict(self):
        return {
            "index": self.index,
            "transactions": [t.to_dict() for t in self.transactions],
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "timestamp": self.timestamp,
            "hash": self.hash
        }

class Blockchain:
    difficulty = 2
    def __init__(self):
        self.chain = []
        self.pending_transactions = []
        if not self.chain:
            genesis = Block(0, [], "0", nonce=0)
            self.chain.append(genesis)

    def add_transaction(self, tx):
        self.pending_transactions.append(tx)

    def mine_pending(self, miner_actor="system"):
        if not self.pending_transactions:
            return None
        index = len(self.chain)
        block = Block(index, list(self.pending_transactions), self.chain[-1].hash)
        block = self.proof_of_work(block)
        self.chain.append(block)
        self.pending_transactions = []
        return block

    def proof_of_work(self, block):
        target = "0" * self.difficulty
        computed_hash = block.compute_hash()
        while not computed_hash.startswith(target):
            block.nonce += 1
            block.timestamp = time.time()
            computed_hash = block.compute_hash()
        block.hash = computed_hash
        return block

    def is_chain_valid(self):
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            prev = self.chain[i-1]
            if current.previous_hash != prev.hash:
                return False
            if current.compute_hash() != current.hash:
                return False
        return True

    def get_product_history(self, product_id):
        history = []
        for block in self.chain:
            for tx in block.transactions:
                if tx.product_id == product_id:
                    history.append({"block_index": block.index, "block_hash": block.hash, "transaction": tx.to_dict(), "block_timestamp": block.timestamp})
        for tx in self.pending_transactions:
            if tx.product_id == product_id:
                history.append({"block_index": None, "block_hash": None, "transaction": tx.to_dict(), "block_timestamp": None})
        return history

# ------------------ Streamlit App ------------------ #
st.set_page_config(page_title="Supply Chain Blockchain Tracker", layout="wide")

# initialize blockchain in session state
if "bc" not in st.session_state:
    st.session_state.bc = Blockchain()

bc = st.session_state.bc

st.title("🚚 Supply Chain Blockchain Tracker")
st.markdown("This app simulates a blockchain for supply chain traceability. Each step in the journey of a product is recorded as a transaction.")

# ---------- Layout ---------- #
col1, col2 = st.columns([1,1])

# ------------------ Left Column: Add Transaction ------------------ #
with col1:
    st.subheader("Add a transaction / Log a step")
    with st.form("tx_form"):
        product_id = st.text_input("Product ID", value="P1001")
        role = st.selectbox("Role", ["Farmer", "Wholesaler", "Distributor", "Retailer", "Customer"])
        actor = st.text_input("Actor (person/company)", value="Actor Name")
        contact = st.text_input("Contact Number", value="1234567890")
        customer_id = st.text_input("Customer ID (if applicable)", value="C1001")
        location = st.text_input("Location", value="City/Market")
        details = st.text_area("Details", value="Describe the step")
        submitted = st.form_submit_button("Add Transaction")
        if submitted:
            tx = Transaction(product_id.strip(), role, actor.strip(), contact.strip(), customer_id.strip(), location.strip(), details.strip(), timestamp=time.time())
            bc.add_transaction(tx)
            st.success("Transaction added to pending pool. Click 'Mine pending transactions' to create a block.")

    def mine_now():
        if not bc.pending_transactions:
            st.info("No pending transactions to mine.")
            return
        with st.spinner("Mining (proof-of-work) ..."):
            block = bc.mine_pending(miner_actor="streamlit_user")
            if block:
                st.success(f"Mined block #{block.index} with hash `{block.hash[:12]}...`")

    st.button("Mine pending transactions", on_click=mine_now)

# ------------------ Right Column: Product History ------------------ #
with col2:
    st.subheader("Query product history")
    query_id = st.text_input("Enter Product ID to trace", value="P1001", key="query")
    if st.button("Show history"):
        history = bc.get_product_history(query_id.strip())
        if not history:
            st.warning("No transactions found for this product ID.")
        else:
            rows = []
            for item in history:
                tx = item["transaction"]
                rows.append({
                    "Block Index": item["block_index"],
                    "Block Hash": (item["block_hash"][:12]+"...") if item["block_hash"] else None,
                    "Role": tx["role"],
                    "Actor": tx["actor"],
                    "Contact": tx["contact"],
                    "Customer ID": tx["customer_id"],
                    "Location": tx["location"],
                    "Details": tx["details"],
                    "Timestamp": pd.to_datetime(tx["timestamp"], unit='s')
                })
            df = pd.DataFrame(rows)
            st.dataframe(df.sort_values(by=["Block Index","Timestamp"], ascending=[True, True]).reset_index(drop=True))

# ------------------ Blockchain Overview ------------------ #
st.markdown("---")
st.subheader("Blockchain Overview")

col3, col4 = st.columns([2,1])
with col3:
    chain_summary = []
    for b in bc.chain:
        chain_summary.append({
            "Index": b.index,
            "Hash": b.hash[:12]+"...",
            "Previous Hash": b.previous_hash[:12]+"..." if b.previous_hash else None,
            "Tx Count": len(b.transactions),
            "Timestamp": pd.to_datetime(b.timestamp, unit='s')
        })
    st.table(pd.DataFrame(chain_summary))

with col4:
    st.write("Chain Status")
    st.write("Valid:", bc.is_chain_valid())
    st.write("Pending transactions:", len(bc.pending_transactions))
    if st.button("Export chain as JSON"):
        js = json.dumps({"chain":[b.to_dict() for b in bc.chain],"pending":[t.to_dict() for t in bc.pending_transactions]}, indent=2)
        st.download_button("Download Blockchain JSON", data=js, file_name="blockchain_export.json", mime="application/json")

# Raw blocks view
st.markdown("### Raw Blocks")
for b in bc.chain:
    with st.expander(f"Block #{b.index} — hash {b.hash[:12]}..."):
        st.json(b.to_dict())
