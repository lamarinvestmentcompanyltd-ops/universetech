from django.core.management.base import BaseCommand
from django.utils.text import slugify

from services.models import ServiceCategory, Service

# (name, slug, tagline, overview, [services])
# Each service: (name, summary, description, deliverables (one per line), best_for, timeline)
DATA = [
    ("Software & Engineering", "software-engineering",
     "Custom systems built around how your business really works.",
     "We design and build software that fits your processes instead of forcing you to change them: "
     "internal systems, integrations, databases and automation that save time and reduce mistakes.",
     [
         ("Custom Software", "Business systems built exactly for the way you work.",
          "Management systems, portals and tools designed from your real workflow: sales, stock, bookings, clients, staff or reports. You get one system instead of many spreadsheets.",
          "Requirements study and written scope\nUser roles and secure login\nDashboard and reports\nTesting and training\nSource code handover on request",
          "Schools, clinics, shops, logistics and growing companies", "4-12 weeks"),
         ("APIs & Integrations", "Connect your systems, payments and third-party services.",
          "We build clean, documented APIs and connect your software to payment providers, SMS and email services, accounting tools and other systems so data flows without retyping.",
          "REST API design and build\nPayment, SMS and email integrations\nAPI documentation\nAuthentication and rate limits\nError logging",
          "Businesses with several tools that do not talk to each other", "2-6 weeks"),
         ("Database Systems", "Reliable, fast and well-structured data storage.",
          "Database design, migration from spreadsheets or old systems, performance tuning and secure backups, so your records are accurate and easy to search.",
          "Database design (PostgreSQL / MySQL)\nData import from Excel or old systems\nIndexing and performance tuning\nAccess control\nBackup plan",
          "Organizations with growing or messy data", "1-4 weeks"),
         ("Automation", "Remove repetitive manual work.",
          "Automatic reports, reminders, invoices, notifications and data entry. We find the tasks that eat your team's hours and make the computer do them.",
          "Workflow review\nScheduled jobs and reminders\nAutomatic email / SMS notifications\nReport generation (PDF / Excel)\nMonitoring of automated tasks",
          "Teams that repeat the same tasks every day or week", "1-4 weeks"),
         ("UI/UX Design", "Interfaces people understand at first sight.",
          "Research, wireframes and clear, modern screens for websites, apps and systems. We design for real users on real phones, so your product is easy to learn and pleasant to use.",
          "User flows and wireframes\nVisual design of key screens\nClickable prototype\nMobile and desktop layouts\nDesign files and style guide",
          "Start-ups and teams building a new product", "1-3 weeks"),
     ]),
    ("Branding & Creative", "branding-creative",
     "A brand that looks as good as your product works.",
     "Your brand is the first thing customers notice. We create consistent, professional visuals for print and social media "
     "so your business looks trustworthy everywhere.",
     [
         ("Logo Design", "A memorable logo that fits your business.",
          "We explore ideas, refine the best direction with you and deliver a logo that works on a business card, a signboard and a social media profile.",
          "Several initial concepts\nRevisions on your chosen concept\nColour and black-and-white versions\nPNG, SVG and PDF files\nBasic usage guide",
          "New businesses and rebrands", "3-7 days"),
         ("Letterhead Design", "Professional letters, invoices and documents.",
          "A letterhead and matching document templates in your brand colours, ready to print or send as PDF.",
          "Letterhead design\nWord / PDF templates\nPrint-ready files\nMatching invoice or quotation layout",
          "Companies, schools and NGOs", "2-4 days"),
         ("Brochures & Flyers", "Printed and digital material that sells.",
          "Clear layouts for brochures, flyers, posters and roll-up banners. We write the structure with you and prepare files for the printer.",
          "Layout and design\nPrint-ready PDF with bleed\nDigital version for WhatsApp and email\nOne round of text edits included",
          "Events, product launches and promotions", "3-7 days"),
         ("Business Profiles", "A company profile that wins trust and tenders.",
          "A well-structured company profile that presents your story, services, team and references professionally for clients, banks and tenders.",
          "Content structure and layout\nPage design and icons\nPDF for email and print\nEditable source file",
          "Companies applying for tenders or funding", "5-10 days"),
         ("Social Media Graphics", "Consistent posts that people stop to read.",
          "Templates and ready-to-post graphics for Instagram, Facebook, LinkedIn and WhatsApp status in your brand style.",
          "Post and story templates\nProfile and cover images\nEditable files\nMonthly packs available",
          "Businesses that post regularly online", "2-5 days"),
         ("Brand Identity", "A full visual identity, not just a logo.",
          "Logo, colours, typography, patterns and guidelines that keep every document, sign and post consistent as you grow.",
          "Logo suite\nColour palette and fonts\nBrand guidelines document\nBusiness card and stationery\nSocial media kit",
          "Growing businesses that want a complete look", "2-4 weeks"),
         ("UI Designs", "Screens designed before a single line of code.",
          "App and website screens designed in detail so you can see, test and approve your product before development starts.",
          "Design of all key screens\nClickable prototype\nDeveloper-ready design files\nDesign system and components",
          "Teams that need to validate an idea first", "1-3 weeks"),
     ]),
    ("Web & Mobile Applications", "web-mobile-applications",
     "Fast, responsive web and mobile apps for modern businesses.",
     "From a simple company website to a full web platform or mobile app, we build products that load quickly, "
     "work on any phone and are secure from day one.",
     [
         ("Website Development", "Professional websites that bring customers.",
          "Fast, mobile-friendly websites with your content, contact and inquiry forms, search-engine basics and an admin area so you can update content yourself.",
          "Custom design for your brand\nMobile-friendly pages\nContact and quote forms\nSEO basics and Google-ready sitemap\nAdmin area to edit content\nTraining on how to use it",
          "Companies, schools, NGOs, shops and professionals", "2-4 weeks"),
         ("Web Applications", "Online systems your team and customers log in to.",
          "Portals, booking and e-commerce platforms, dashboards and marketplaces with user accounts, roles, payments and reporting.",
          "User accounts and roles\nOnline payments (MoMo / cards) where needed\nAdmin dashboard\nEmail notifications\nSecurity hardening and testing",
          "Businesses moving a process online", "6-16 weeks"),
         ("Mobile Applications", "Android and iOS apps people enjoy using.",
          "Cross-platform mobile apps connected to a secure backend, with push notifications, offline-friendly screens and store publishing support.",
          "Android and iOS app\nBackend and API\nPush notifications\nPlay Store / App Store publishing support\nPost-launch fixes",
          "Start-ups and companies reaching customers on phones", "8-20 weeks"),
     ]),
    ("Hosting & DevOps", "hosting-devops",
     "Reliable infrastructure, set up and looked after.",
     "We put your project online and keep it fast, secure and available: hosting, domains, security certificates, "
     "deployment, backups and monitoring.",
     [
         ("Web Hosting", "Fast, secure hosting for your website or app.",
          "Managed hosting with HTTPS, regular updates and support from the same team that built your project.",
          "Hosting set-up\nHTTPS included\nEmail and database support\nUptime care\nSupport tickets",
          "Any website or web application", "Same day"),
         ("Domain Registration", "Your own .rw, .com or other domain name.",
          "We help you choose, register and connect a domain name, and remind you before it expires so you never lose it.",
          "Name search and registration\nDNS set-up\nBusiness email pointing\nRenewal reminders",
          "New websites and businesses", "1-2 days"),
         ("SSL Certificates", "The padlock that protects your visitors.",
          "HTTPS certificates installed and renewed automatically, so browsers trust your site and customer data is encrypted.",
          "Certificate installation\nAutomatic renewal\nForced HTTPS redirect\nSecurity headers",
          "Every public website", "Same day"),
         ("Cloud & Server Setup", "Servers configured the right way.",
          "Cloud and VPS servers prepared with security, firewalls, databases, web servers and sensible resource sizing.",
          "Server provisioning\nFirewall and access hardening\nDatabase and web server set-up\nDocumentation of what was done",
          "Growing systems that outgrow shared hosting", "2-5 days"),
         ("Deployment", "Move your project live safely.",
          "Careful go-live with environment settings, database migration, domain and certificate set-up, and a rollback plan if something goes wrong.",
          "Production configuration\nData migration\nDomain and HTTPS connection\nPost-launch checks",
          "Teams with a finished project that needs to go online", "1-3 days"),
         ("CI/CD Pipelines", "Automatic testing and release of your code.",
          "Pipelines that test every change and deploy it automatically, so releases are faster and safer.",
          "Automated tests on every push\nOne-click or automatic deployment\nStaging environment\nRelease notes workflow",
          "Development teams shipping often", "3-7 days"),
         ("Backups", "Sleep well knowing your data is safe.",
          "Automatic daily backups of databases and files, stored away from the main server, with restore tests so you know they work.",
          "Automatic scheduled backups\nOff-site storage\nRestore test\nRetention plan",
          "Any business that cannot afford to lose data", "1-2 days"),
         ("Monitoring & Logging", "Know about problems before your customers do.",
          "Uptime checks, error logs and alerts by email or WhatsApp so issues are found and fixed quickly.",
          "Uptime monitoring\nError and access logs\nAlert rules\nMonthly health summary",
          "Systems customers depend on every day", "1-3 days"),
         ("Maintenance & Support", "We keep looking after your system.",
          "Regular updates, security patches, small improvements and fast help when something breaks, under a clear support plan.",
          "Security updates\nBug fixes\nSmall content and feature changes\nPriority support tickets\nMonthly report",
          "Clients who want a technology partner after launch", "Ongoing"),
     ]),
]


class Command(BaseCommand):
    help = "Create or complete the Universe Tech service catalog (safe to re-run; never overwrites text you edited)."

    def handle(self, *args, **opts):
        for i, (name, cslug, tag, overview, items) in enumerate(DATA):
            cat, created = ServiceCategory.objects.get_or_create(
                slug=cslug, defaults={"name": name, "tagline": tag, "overview": overview, "order": i})
            if not created and not cat.overview:
                cat.overview = overview
                cat.save(update_fields=["overview"])
            for j, (sname, summary, desc, deliv, best, timeline) in enumerate(items):
                svc, made = Service.objects.get_or_create(
                    slug=slugify(sname),
                    defaults={"category": cat, "name": sname, "order": j, "summary": summary, "description": desc,
                              "deliverables": deliv, "best_for": best, "timeline": timeline})
                if not made:   # only fill what is still empty, so edits made in the admin are kept
                    changed = []
                    for field, value in (("summary", summary), ("description", desc), ("deliverables", deliv),
                                         ("best_for", best), ("timeline", timeline)):
                        if not getattr(svc, field):
                            setattr(svc, field, value)
                            changed.append(field)
                    if changed:
                        svc.save(update_fields=changed)
        self.stdout.write(self.style.SUCCESS("Service catalog ready."))
