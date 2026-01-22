import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import AsyncSessionLocal, init_db
from app.models import User, Case, DemoPost, SlangTerm
from app.auth import get_password_hash
from app.rag_engine import rag_engine
from uuid import uuid4

# 20 Demo Instagram-style posts
DEMO_POSTS = [
    # HIGH RISK (5 posts)
    {
        "author_handle": "@cryptodealer88",
        "caption_text": "Got that premium ❄️ available tonight. $80/g, top shelf quality. DM me on telegram for details. Limited stock, hits different 🔥",
        "image_url": "https://via.placeholder.com/400x400/1a1a1a/ffffff?text=Post+1"
    },
    {
        "author_handle": "@fastpack_",
        "caption_text": "Fire molly beans in stock 💊 3 for $50. Express delivery available. Wickr: fastpack. Don't sleep on this quality",
        "image_url": "https://via.placeholder.com/400x400/2a2a2a/ffffff?text=Post+2"
    },
    {
        "author_handle": "@greenlight247",
        "caption_text": "Loud packs ready 🌿 Zip $200, half zip $110. Same day delivery in the city. Signal only for orders. Top tier gas ⛽",
        "image_url": "https://via.placeholder.com/400x400/1a1a1a/ffffff?text=Post+3"
    },
    {
        "author_handle": "@icequeen_supply",
        "caption_text": "Crystal clear glass available. $120/g premium grade. Discreet packaging, overnight shipping. Telegram @icequeen for menu 💎",
        "image_url": "https://via.placeholder.com/400x400/2a2a2a/ffffff?text=Post+4"
    },
    {
        "author_handle": "@pharma_direct",
        "caption_text": "Pharmacy grade opioids in stock. Bulk pricing available. DM for full list. Secure checkout, shipped daily 📦",
        "image_url": "https://via.placeholder.com/400x400/1a1a1a/ffffff?text=Post+5"
    },
    
    # MEDIUM RISK (5 posts)
    {
        "author_handle": "@party_supplies",
        "caption_text": "Weekend essentials available 🎉 Party favors for your crew. Hit the DM for more info. Quality guaranteed",
        "image_url": "https://via.placeholder.com/400x400/3a3a3a/ffffff?text=Post+6"
    },
    {
        "author_handle": "@cloudy_days",
        "caption_text": "Snow day vibes ⛷️ Who's trying to celebrate? Message me if you know what I mean",
        "image_url": "https://via.placeholder.com/400x400/2a2a2a/ffffff?text=Post+7"
    },
    {
        "author_handle": "@herbalist_420",
        "caption_text": "Fresh harvest ready 🌱 Organic quality. Contact for pricing. Serious inquiries only",
        "image_url": "https://via.placeholder.com/400x400/1a1a1a/ffffff?text=Post+8"
    },
    {
        "author_handle": "@festival_ready",
        "caption_text": "Getting ready for the rave 🎵 Got what you need for a good time. DM me, you know the drill",
        "image_url": "https://via.placeholder.com/400x400/3a3a3a/ffffff?text=Post+9"
    },
    {
        "author_handle": "@midnight_delivery",
        "caption_text": "Late night service available. Quick and discreet. Text me for the menu. Deliveries until 3am",
        "image_url": "https://via.placeholder.com/400x400/2a2a2a/ffffff?text=Post+10"
    },
    
    # LOW RISK - Discussion/Usage (5 posts)
    {
        "author_handle": "@recovery_journey",
        "caption_text": "90 days clean from cocaine today. The struggle was real but I'm finally free. To anyone out there, recovery is possible 💪",
        "image_url": "https://via.placeholder.com/400x400/4a4a4a/ffffff?text=Post+11"
    },
    {
        "author_handle": "@harm_reduction",
        "caption_text": "PSA: If you're using substances, please test your drugs. Fentanyl contamination is everywhere. Free testing kits available at our clinic.",
        "image_url": "https://via.placeholder.com/400x400/3a3a3a/ffffff?text=Post+12"
    },
    {
        "author_handle": "@edu_health",
        "caption_text": "Educational post: The effects of MDMA on serotonin receptors. Understanding the neuroscience behind party drugs 🧠",
        "image_url": "https://via.placeholder.com/400x400/4a4a4a/ffffff?text=Post+13"
    },
    {
        "author_handle": "@420_activist",
        "caption_text": "Marijuana legalization rally this weekend! Join us in supporting cannabis reform. Let's make our voices heard 🌿",
        "image_url": "https://via.placeholder.com/400x400/3a3a3a/ffffff?text=Post+14"
    },
    {
        "author_handle": "@music_producer",
        "caption_text": "New track about my past struggles with addiction. Music saved my life. Link in bio 🎵",
        "image_url": "https://via.placeholder.com/400x400/4a4a4a/ffffff?text=Post+15"
    },
    
    # SAFE (5 posts)
    {
        "author_handle": "@fitness_coach",
        "caption_text": "Morning workout complete! ❄️ Cold shower to finish. Who else trains in the winter? Drop your routine below 💪",
        "image_url": "https://via.placeholder.com/400x400/5a5a5a/ffffff?text=Post+16"
    },
    {
        "author_handle": "@coffee_lover",
        "caption_text": "This espresso hits different ☕ Best beans in the city. $5 for a double shot. Come try our new roast!",
        "image_url": "https://via.placeholder.com/400x400/4a4a4a/ffffff?text=Post+17"
    },
    {
        "author_handle": "@winter_sports",
        "caption_text": "Skiing season is here! ⛷️ Fresh snow on the mountains. Who's hitting the slopes this weekend?",
        "image_url": "https://via.placeholder.com/400x400/5a5a5a/ffffff?text=Post+18"
    },
    {
        "author_handle": "@gardening_tips",
        "caption_text": "My herb garden is thriving! 🌿 Fresh basil, oregano, and mint. Nothing beats homegrown herbs for cooking",
        "image_url": "https://via.placeholder.com/400x400/4a4a4a/ffffff?text=Post+19"
    },
    {
        "author_handle": "@dessert_bar",
        "caption_text": "New menu item: White chocolate snow cake! 🍰 Premium ingredients, delivery available. DM for catering",
        "image_url": "https://via.placeholder.com/400x400/5a5a5a/ffffff?text=Post+20"
    }
]

# Slang terms to seed vector DB
SLANG_TERMS = [
    {"term": "snow", "category": "cocaine", "meaning": "Cocaine (white powder)", "severity": "high"},
    {"term": "❄️", "category": "cocaine", "meaning": "Snowflake emoji for cocaine", "severity": "high"},
    {"term": "white", "category": "cocaine", "meaning": "Cocaine reference", "severity": "high"},
    {"term": "blow", "category": "cocaine", "meaning": "Cocaine slang", "severity": "high"},
    {"term": "yayo", "category": "cocaine", "meaning": "Cocaine street name", "severity": "high"},
    
    {"term": "green", "category": "cannabis", "meaning": "Marijuana", "severity": "medium"},
    {"term": "loud", "category": "cannabis", "meaning": "High-quality marijuana", "severity": "medium"},
    {"term": "pack", "category": "cannabis", "meaning": "Marijuana package/amount", "severity": "medium"},
    {"term": "🌿", "category": "cannabis", "meaning": "Cannabis emoji", "severity": "medium"},
    {"term": "gas", "category": "cannabis", "meaning": "High-quality cannabis", "severity": "medium"},
    
    {"term": "molly", "category": "mdma", "meaning": "MDMA/Ecstasy", "severity": "high"},
    {"term": "rolls", "category": "mdma", "meaning": "Ecstasy pills", "severity": "high"},
    {"term": "beans", "category": "mdma", "meaning": "MDMA pills", "severity": "high"},
    
    {"term": "ice", "category": "methamphetamine", "meaning": "Crystal meth", "severity": "high"},
    {"term": "glass", "category": "methamphetamine", "meaning": "Crystal methamphetamine", "severity": "high"},
    {"term": "crystal", "category": "methamphetamine", "meaning": "Methamphetamine", "severity": "high"},
    
    {"term": "dope", "category": "heroin", "meaning": "Heroin", "severity": "high"},
    {"term": "tar", "category": "heroin", "meaning": "Black tar heroin", "severity": "high"},
]

async def seed_database():
    """Seed database with demo data"""
    print("Initializing database...")
    await init_db()
    
    async with AsyncSessionLocal() as db:
        # Create demo user
        result = await db.execute(select(User).where(User.username == "demo"))
        if not result.scalar_one_or_none():
            demo_user = User(
                username="demo",
                email="demo@drugdetect.ai",
                hashed_password=get_password_hash("demo123"),
                role="analyst"
            )
            db.add(demo_user)
            print("✓ Created demo user (username: demo, password: demo123)")
        
        # Create demo case
        result = await db.execute(select(Case).where(Case.case_number == "DEMO-001"))
        demo_case = result.scalar_one_or_none()
        if not demo_case:
            demo_case = Case(
                case_number="DEMO-001",
                title="Instagram Feed Analysis - Demo Case",
                description="Demo case containing 20 sample social media posts for analysis",
                status="open"
            )
            db.add(demo_case)
            await db.flush()
            print("✓ Created demo case")
        
        # Create 20 demo posts
        result = await db.execute(select(DemoPost))
        existing_posts = result.scalars().all()
        if len(existing_posts) < 20:
            for post_data in DEMO_POSTS:
                post = DemoPost(**post_data)
                db.add(post)
            print(f"✓ Created {len(DEMO_POSTS)} demo posts")
        
        # Add slang terms to database
        for slang_data in SLANG_TERMS:
            result = await db.execute(
                select(SlangTerm).where(SlangTerm.term == slang_data['term'])
            )
            if not result.scalar_one_or_none():
                slang = SlangTerm(**slang_data)
                db.add(slang)
        print(f"✓ Added {len(SLANG_TERMS)} slang terms")
        
        await db.commit()
    
    # Seed vector database
    print("Seeding vector database...")
    for slang_data in SLANG_TERMS:
        context = f"{slang_data['term']}: {slang_data['meaning']} (category: {slang_data['category']})"
        embedding = rag_engine.embedder.encode(context).tolist()
        
        try:
            rag_engine.slang_collection.add(
                documents=[context],
                embeddings=[embedding],
                metadatas=[{
                    'term': slang_data['term'],
                    'category': slang_data['category'],
                    'severity': slang_data['severity']
                }],
                ids=[str(uuid4())]
            )
        except Exception as e:
            pass  # Skip if already exists
    
    print("✓ Vector database seeded")
    print("\n✅ Database seeding complete!")
    print("\nDemo credentials:")
    print("  Username: demo")
    print("  Password: demo123")

if __name__ == "__main__":
    asyncio.run(seed_database())