"""
Mock ингестор для генерации тестовых данных (Украина, Европа, США)
"""
import random
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from faker import Faker

from models.vacancy import Vacancy, SalaryRange, ExperienceLevel, EmploymentType
from models.company import Company, CompanyTrustProfile, CompanySize, RiskFlag, RiskFlagSeverity


class MockIngestor:
    """Генератор тестовых данных для системы (Украина/Европа/США фокус)"""
    
    def __init__(self, locale: str = "en_US"):
        self.fake = Faker(locale)
        
        # Наборы данных для генерации - международные
        self.tech_stack = [
            "Python", "JavaScript", "Java", "C++", "C#", "Go", "Rust", "PHP", "Ruby",
            "TypeScript", "Swift", "Kotlin", "Dart", "Scala", "R", "SQL", "NoSQL",
            "Django", "Flask", "FastAPI", "React", "Vue", "Angular", "Node.js",
            "Spring", "Laravel", "Ruby on Rails", "Express.js", "Next.js", "Nuxt.js",
            "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "Cassandra",
            "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Terraform", "Ansible",
            "Git", "CI/CD", "Jenkins", "GitLab", "GitHub Actions", "Jira", "Confluence"
        ]
        
        self.positions = [
            "Backend Developer", "Frontend Developer", "Full Stack Developer",
            "DevOps Engineer", "Data Engineer", "Data Scientist", "ML Engineer",
            "QA Engineer", "Software Architect", "Team Lead", "CTO", "Engineering Manager",
            "Mobile Developer", "iOS Developer", "Android Developer", "React Native Developer",
            "Embedded Developer", "Game Developer", "Security Engineer", "SRE"
        ]
        
        self.industries = [
            "IT", "FinTech", "EdTech", "HealthTech", "E-commerce", "SaaS",
            "Gaming", "Media", "Telecom", "Banking", "Insurance", "Retail",
            "Manufacturing", "Logistics", "Transportation", "Energy", "Real Estate"
        ]
        
        # Украина, Европа, США локации
        self.locations_ukraine = [
            "Kyiv, Ukraine", "Lviv, Ukraine", "Odesa, Ukraine", "Kharkiv, Ukraine", 
            "Dnipro, Ukraine", "Vinnytsia, Ukraine", "Zhytomyr, Ukraine",
            "Ivano-Frankivsk, Ukraine", "Ternopil, Ukraine", "Chernivtsi, Ukraine"
        ]
        
        self.locations_europe = [
            "Berlin, Germany", "London, UK", "Paris, France", "Amsterdam, Netherlands",
            "Warsaw, Poland", "Prague, Czech Republic", "Vienna, Austria",
            "Stockholm, Sweden", "Oslo, Norway", "Helsinki, Finland",
            "Madrid, Spain", "Rome, Italy", "Lisbon, Portugal", "Athens, Greece",
            "Dublin, Ireland", "Brussels, Belgium", "Zurich, Switzerland"
        ]
        
        self.locations_usa = [
            "New York, NY, USA", "San Francisco, CA, USA", "Los Angeles, CA, USA",
            "Seattle, WA, USA", "Austin, TX, USA", "Boston, MA, USA",
            "Chicago, IL, USA", "Denver, CO, USA", "Miami, FL, USA",
            "Atlanta, GA, USA", "Portland, OR, USA", "Washington, DC, USA"
        ]
        
        self.locations_canada = [
            "Toronto, Canada", "Vancouver, Canada", "Montreal, Canada",
            "Calgary, Canada", "Ottawa, Canada", "Edmonton, Canada"
        ]
        
        self.locations_remote = [
            "Remote (EU timezone)", "Remote (US timezone)", "Remote (Global)",
            "Hybrid (Office/Remote)", "Remote (Flexible hours)"
        ]
        
        # Международные и украинские компании
        self.company_names_international = [
            "Google", "Microsoft", "Amazon", "Apple", "Meta", "Netflix", "Tesla", "Spotify",
            "Salesforce", "Adobe", "Intel", "IBM", "Oracle", "SAP", "Shopify", "Slack",
            "Zoom", "Uber", "Airbnb", "Stripe", "GitHub", "GitLab", "Atlassian"
        ]
        
        self.company_names_ukraine = [
            "Grammarly", "MacPaw", "Ajax Systems", "Bitfury", "People.ai",
            "Readdle", "Petcube", "Viewdle", "Jooble", "Djangostars",
            "SoftServe", "EPAM Ukraine", "Luxoft Ukraine", "Ciklum", "GlobalLogic"
        ]
        
        self.company_names_europe = [
            "Spotify", "Booking.com", "TransferWise", "Klarna", "Revolut",
            "Delivery Hero", "Zalando", "HelloFresh", "N26", "BlaBlaCar",
            "Supercell", "Rovio", "King", "Miro", "GitLab"
        ]
        
        self.company_names_usa = [
            "Google", "Microsoft", "Amazon", "Apple", "Meta", "Netflix", "Tesla",
            "Salesforce", "Adobe", "Intel", "IBM", "Oracle", "Uber", "Airbnb",
            "Stripe", "Twilio", "Snowflake", "Datadog", "Cloudflare"
        ]
        
        # Домены компаний
        self.company_domains = [
            "google.com", "microsoft.com", "amazon.com", "apple.com", "meta.com",
            "netflix.com", "tesla.com", "salesforce.com", "adobe.com", "intel.com",
            "ibm.com", "oracle.com", "spotify.com", "shopify.com", "slack.com",
            "zoom.us", "uber.com", "airbnb.com", "stripe.com", "github.com",
            "gitlab.com", "grammarly.com", "macpaw.com", "ajax.systems",
            "readdle.com", "jooble.org", "softserveinc.com", "epam.com",
            "luxoft.com", "ciklum.com", "globallogic.com"
        ]
        
        # Украинские домены
        self.company_domains_ua = [
            "grammarly.com", "macpaw.com", "ajax.systems", "bitfury.com",
            "people.ai", "readdle.com", "petcube.com", "jooble.org",
            "softserveinc.com", "epam.com", "luxoft.com", "ciklum.com",
            "globallogic.com", "djangostars.com"
        ]
        
        # Описания компаний
        self.company_descriptions = [
            "Leading technology company specializing in innovative software solutions.",
            "Global enterprise providing cutting-edge IT services and consulting.",
            "Fast-growing startup disrupting the industry with AI-powered products.",
            "Established tech firm with focus on cloud computing and cybersecurity.",
            "Innovative company building the future of digital transformation.",
            "Pioneering SaaS platform serving millions of customers worldwide.",
            "Tech giant with commitment to open source and developer tools.",
            "Product company creating intuitive software for everyday users.",
            "B2B enterprise solutions provider with global client base.",
            "Remote-first company with distributed team across multiple countries."
        ]
    
    def generate_mock_vacancies(self, count: int = 50) -> List[Vacancy]:
        """Генерирует тестовые вакансии"""
        vacancies = []
        
        for i in range(count):
            vacancy_id = f"vac_{random.randint(10000, 99999)}"
            
            # Выбираем тип компании
            company_type = random.choice(["international", "ukraine", "europe", "usa"])
            
            if company_type == "international":
                company_name = random.choice(self.company_names_international)
            elif company_type == "ukraine":
                company_name = random.choice(self.company_names_ukraine)
            elif company_type == "europe":
                company_name = random.choice(self.company_names_europe)
            else:  # usa
                company_name = random.choice(self.company_names_usa)
            
            # Выбираем локацию
            location_type = random.choices(
                ["ukraine", "europe", "usa", "canada", "remote"],
                weights=[0.3, 0.3, 0.2, 0.1, 0.1]  # Частоты
            )[0]
            
            if location_type == "ukraine":
                location = random.choice(self.locations_ukraine)
                country = "Ukraine"
            elif location_type == "europe":
                location = random.choice(self.locations_europe)
                country = location.split(", ")[-1]
            elif location_type == "usa":
                location = random.choice(self.locations_usa)
                country = "USA"
            elif location_type == "canada":
                location = random.choice(self.locations_canada)
                country = "Canada"
            else:  # remote
                location = random.choice(self.locations_remote)
                country = "Remote"
            
            # Генерируем зарплату
            salary_min = random.randint(2000, 8000)
            salary_max = salary_min + random.randint(1000, 5000)
            
            # Уровень опыта
            experience_levels = list(ExperienceLevel)
            exp_level = random.choice(experience_levels)
            
            # Тип занятости
            employment_types = list(EmploymentType)
            emp_type = random.choice(employment_types)
            
            # Стек технологий
            tech_count = random.randint(3, 8)
            requirements = random.sample(self.tech_stack, tech_count)
            
            # Обязанности
            responsibilities = [
                "Develop and maintain high-quality software solutions",
                "Collaborate with cross-functional teams",
                "Write clean, efficient, and well-documented code",
                "Participate in code reviews",
                "Contribute to architectural decisions",
                "Optimize application performance",
                "Implement automated tests",
                "Stay up-to-date with technology trends"
            ]
            
            # Бенефиты
            benefits = [
                "Competitive salary",
                "Health insurance",
                "Remote work options",
                "Flexible working hours",
                "Professional development budget",
                "Stock options",
                "Paid time off",
                "Team building events"
            ]
            
            # Даты
            days_ago = random.randint(0, 30)
            posted_at = datetime.now() - timedelta(days=days_ago)
            
            # Создаём вакансию
            vacancy = Vacancy(
                vacancy_id=vacancy_id,
                source="mock",
                source_id=f"mock_{i}",
                title=f"{random.choice(self.positions)}",
                company_id=f"comp_{random.randint(1000, 9999)}",
                company_name=company_name,
                company_domain=random.choice(self.company_domains),
                location=location,
                country=country,
                city=location.split(", ")[0],
                remote_possible=random.choice([True, False]),
                remote_level=random.choice([None, "fully_remote", "hybrid"]),
                description=self._generate_description(company_name),
                short_description=f"Join {company_name} as a {exp_level.value} developer",
                requirements=requirements,
                responsibilities=random.sample(responsibilities, random.randint(3, 5)),
                benefits=random.sample(benefits, random.randint(2, 4)),
                experience_level=exp_level,
                employment_type=emp_type,
                industry=random.choice(self.industries),
                department=random.choice(["Engineering", "Product", "R&D", "IT"]),
                salary_range=SalaryRange(
                    min=salary_min,
                    max=salary_max,
                    currency="USD",
                    period="month"
                ),
                salary_disclosed=random.choice([True, False]),
                posted_at=posted_at,
                expires_at=posted_at + timedelta(days=60),
                application_url=f"https://careers.{company_name.lower().replace(' ', '')}.com/jobs/{vacancy_id}",
                internal_reference=None,
                tags=[exp_level.value, location_type, emp_type.value],
                description_quality_score=random.uniform(0.6, 0.95),
                requirements_clarity_score=random.uniform(0.5, 0.9),
                scam_probability=random.uniform(0.0, 0.2),  # Низкая вероятность скама
                is_active=True,
                is_verified=random.choice([True, False]),
                raw_data={"generator": "mock_ingestor_v2"}
            )
            
            vacancies.append(vacancy)
        
        return vacancies
    
    def generate_mock_companies(self, count: int = 20) -> List[CompanyTrustProfile]:
        """Генерирует тестовые компании"""
        companies = []
        
        for i in range(count):
            company_id = f"comp_{random.randint(1000, 9999)}"
            
            # Выбираем тип компании
            company_type = random.choices(
                ["international", "ukraine", "europe", "usa"],
                weights=[0.4, 0.3, 0.2, 0.1]
            )[0]
            
            if company_type == "international":
                company_name = random.choice(self.company_names_international)
            elif company_type == "ukraine":
                company_name = random.choice(self.company_names_ukraine)
            elif company_type == "europe":
                company_name = random.choice(self.company_names_europe)
            else:  # usa
                company_name = random.choice(self.company_names_usa)
            
            # Домен
            if company_type == "ukraine":
                domain = random.choice(self.company_domains_ua)
            else:
                domain = random.choice([d for d in self.company_domains if company_name.lower() in d or random.choice([True, False])])
            
            # Размер компании
            size_weights = [0.1, 0.2, 0.4, 0.2, 0.1]  # micro, small, medium, large, enterprise
            company_size = random.choices(
                list(CompanySize),
                weights=size_weights
            )[0]
            
            # Генерируем trust метрики
            # Более крупные компании обычно имеют лучшие метрики
            base_score = 0.5
            if company_size in [CompanySize.LARGE, CompanySize.ENTERPRISE]:
                base_score += 0.2
            elif company_size == CompanySize.MEDIUM:
                base_score += 0.1
            
            payment_history_score = min(1.0, base_score + random.uniform(-0.2, 0.3))
            review_consistency_score = min(1.0, base_score + random.uniform(-0.1, 0.2))
            hiring_process_score = min(1.0, base_score + random.uniform(-0.15, 0.25))
            
            # Текучесть кадров (чем больше компания, тем обычно меньше текучесть)
            churn_base = 0.2
            if company_size in [CompanySize.LARGE, CompanySize.ENTERPRISE]:
                churn_base -= 0.1
            employee_churn_rate = max(0.0, churn_base + random.uniform(-0.1, 0.15))
            
            # Год основания
            current_year = datetime.now().year
            founded_year = random.randint(current_year - 30, current_year - 1)
            
            # Риск флаги (чем меньше компания, тем больше вероятность флагов)
            risk_flags = []
            if company_size in [CompanySize.MICRO, CompanySize.SMALL]:
                if random.random() < 0.3:  # 30% вероятность флага
                    flag_severity = random.choices(
                        list(RiskFlagSeverity),
                        weights=[0.4, 0.3, 0.2, 0.1]  # low, medium, high, critical
                    )[0]
                    
                    flag = RiskFlag(
                        flag_type=random.choice(["delayed_payments", "high_turnover", "vague_contracts"]),
                        severity=flag_severity,
                        description=random.choice([
                            "Occasional delays in salary payments",
                            "Higher than industry average employee turnover",
                            "Vague employment contract terms"
                        ]),
                        source="mock_data",
                        detected_at=datetime.now() - timedelta(days=random.randint(10, 100))
                    )
                    risk_flags.append(flag)
            
            # Количество отзывов
            total_reviews = random.randint(10, 1000)
            average_rating = random.uniform(3.5, 4.8)
            
            # Создаём компанию
            # Создаем Trust Profiles
            from models.company import RiskLevel, VerificationStatus, PositiveSignal
            
            trust_profile = CompanyTrustProfile(
                trust_score=payment_history_score * 0.4 + review_consistency_score * 0.4 + hiring_process_score * 0.2,
                risk_level=RiskLevel.LOW if base_score > 0.6 else RiskLevel.MEDIUM,
                verification_status=VerificationStatus.VERIFIED_HIGH_TRUST if random.random() > 0.3 else VerificationStatus.UNVERIFIED,
                red_flags=risk_flags,
                positive_signals=[],
                last_updated=datetime.now()
            )

            # Создаём компанию
            company = Company(
                company_id=company_id,
                name=company_name,
                domains=[domain],
                description=self._generate_description(company_name),
                industry=random.choice(self.industries),
                founded_year=founded_year,
                headquarters=random.choice([
                    "Kyiv, Ukraine", "Lviv, Ukraine", "London, UK", 
                    "Berlin, Germany", "San Francisco, USA", "New York, USA"
                ]),
                social_profiles={
                   "linkedin": f"https://www.linkedin.com/company/{company_name.lower().replace(' ', '-')}",
                   "glassdoor": f"https://www.glassdoor.com/Overview/Working-at-{company_name.replace(' ', '-')}.htm"
                },
                employee_count_history={},
                tech_stack=[],
                glassdoor_rating=average_rating,
                linkedin_follower_count=random.randint(1000, 500000),
                trust_profile=trust_profile
            )
            
            companies.append(company)
        
        return companies
    
    def _generate_description(self, company_name: str) -> str:
        """Генерирует описание вакансии"""
        templates = [
            f"""About {company_name}:
{company_name} is a leading technology company that builds innovative solutions for millions of users worldwide. We value creativity, collaboration, and cutting-edge technology.

The Role:
We are looking for a talented developer to join our team. You will work on challenging projects that have real impact on our users.

What you'll do:
• Design, develop, and maintain software applications
• Collaborate with product managers and designers
• Write clean, efficient, and well-tested code
• Participate in code reviews and architectural discussions
• Stay updated with the latest technology trends

Requirements:
• 3+ years of professional experience
• Strong understanding of software development principles
• Experience with modern development tools and practices
• Excellent problem-solving skills
• Good communication skills in English

What we offer:
• Competitive salary and benefits
• Remote work options
• Professional development opportunities
• Collaborative and inclusive work environment
• Meaningful work with global impact""",
            
            f"""Join {company_name}:
We're building the future of technology and we need your help! Our team is distributed across multiple countries, working together to create amazing products.

Position Overview:
As a member of our engineering team, you'll contribute to projects that serve customers around the world. We believe in ownership, autonomy, and continuous learning.

Key Responsibilities:
• Develop new features and improve existing ones
• Write technical documentation
• Participate in agile development processes
• Mentor junior team members
• Contribute to open source projects

Qualifications:
• Bachelor's degree in Computer Science or related field (or equivalent experience)
• Proven track record of successful project delivery
• Experience with cloud technologies and microservices
• Strong analytical and debugging skills
• Ability to work independently and in a team

Benefits:
• Flexible working hours
• Health and wellness programs
• Stock options for employees
• Conference and learning budget
• Home office setup allowance"""
        ]
        
        return random.choice(templates)
    
    def generate_mock_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Генерирует тестовый профиль пользователя"""
        from models.user import UserProfile, HardRequirements, SoftPreferences, ContextHistory
        from models.user import CareerGoal, RiskTolerance, CompanySize
        
        # Стек технологий
        primary_tech = random.sample(self.tech_stack, random.randint(3, 5))
        secondary_tech = random.sample([t for t in self.tech_stack if t not in primary_tech], random.randint(2, 4))
        
        # Локации (предпочтения Украины и удаленки)
        locations = random.sample(self.locations_ukraine + ["Remote", "Europe", "USA"], random.randint(1, 3))
        
        # Создаем профиль
        profile = {
            "user_id": user_id,
            "experience_level": random.choice(["junior", "mid", "senior"]),
            "primary_tech_stack": primary_tech,
            "secondary_tech_stack": secondary_tech,
            "hard_requirements": {
                "min_salary": random.choice([2000, 3000, 4000, 5000, 6000]),
                "locations": locations,
                "remote_only": random.choice([True, False]),
                "tech_stack_required": primary_tech[:2],  # Главные технологии
                "avoid_companies": [],  # Пустой черный список
                "employment_type": ["full-time"]
            },
            "soft_preferences": {
                "career_goals": random.sample(list(CareerGoal), random.randint(1, 3)),
                "risk_tolerance": RiskTolerance(value=random.uniform(0.3, 0.8)),
                "company_size_preference": random.sample(list(CompanySize), random.randint(1, 3)),
                "industry_preferences": random.sample(self.industries, random.randint(1, 3)),
                "work_life_balance_weight": random.uniform(0.5, 0.9),
                "learning_opportunities_weight": random.uniform(0.6, 0.95)
            }
        }
        
        return profile
