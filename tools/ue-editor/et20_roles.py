"""Front to rear. See docs/50_eternal_train_redesign.md, shorter roster with one home lobby."""
roles=["Hall","Power","Workshop","Forge","Post","Freight","Market","Rows","Auction","Exchange","Clinic","Ward","Commons","Library","Sleeper","Dining","Habitat","Tail"]
works=('Tender','Power','Workshop','Forge','Post','Freight')
trade=('Market','Rows','Auction','Exchange')
care=('Clinic','Ward')
civil=('Hall','Commons','Library')
sleep=('Sleeper','Dining','Habitat','Tail')
def shell(role):
    return {'HL01':'HL01R','Tender':'Bunker'}.get(role,'D_'+role)
def paint(role):
    return {'Tender':'coal','Power':'iron','Workshop':'rust','Forge':'coal','Post':'redwood','Freight':'dark',
            'Market':'rust','Rows':'spruce','Auction':'gold','Exchange':'redwood','Clinic':'cream','Ward':'paint',
            'Hall':'rust','Library':'spruce','Commons':'redwood','Sleeper':'teal','Dining':'redwood','Habitat':'wood','Tail':'spruce'}[role]
