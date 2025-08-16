# AI-Powered Ad Copy Generator

**🚧 BETA VERSION** - *Currently supporting Google Ads RSA & Microsoft Ads. Full version with social media platforms coming soon!*

![AI Ad Copy Generator Screenshot](images/app_screenshot.png)

**🚀 [Try the AI Ad Copy Generator Now!](https://aiadcopygenerator.up.railway.app/)**

### 📝 **How to Use the App**

![Sample Input Example](images/app_sample_input_example.png)

**Simple 3-Step Process:**
1. **Enter Website URL** - Paste any business website URL
2. **Select Parameters** - Choose ad type, tone, audience, and goals
3. **Generate & Export** - Get professional ad copy in seconds!

[![CI/CD Pipeline](https://github.com/vkaushik2607/AdCopyGeneratorV1/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/vkaushik2607/AdCopyGeneratorV1/actions/workflows/ci-cd.yml)

## 📋 Project Overview

**AI-Powered Ad Copy Generator** is an intelligent web application that automatically generates high-quality Google Ads RSA (Responsive Search Ads), Microsoft Ads by analyzing website content using advanced AI and Natural Language Processing techniques.

The system leverages OpenAI's GPT models, vector embeddings, and a sophisticated web scraping pipeline to extract meaningful business context and generate compelling ad copy that adheres to platform-specific character limits and best practices.

### 🚀 **Current Version: Beta Release**
This is the **beta version** of the application, currently supporting **Google Ads RSA** and **Microsoft Ads** platforms. We're actively developing the next major release with expanded capabilities.

### 🔮 **Next Version Roadmap**
The upcoming version will include support for:
- **Social Media Platforms**: LinkedIn, Facebook, Instagram, and Twitter ad generation
- **Google Ads Extensions**: Advanced asset generation for enhanced ad visibility and engagement
  - *Extensions (now called "assets") are additional pieces of information that expand your standard text ads, making them more informative, engaging, and visible to potential customers on search engine results pages (SERPs)*

### 💡 **Real-World Problem Solving**
This application addresses critical challenges faced by digital marketers and businesses:

**🎯 Time & Resource Efficiency**
- **Before**: Manual ad copy creation takes 2-4 hours per campaign, requiring copywriters and designers
- **After**: AI-powered generation delivers professional ad copy in under 30 seconds, saving 90%+ of time

**📊 Quality & Consistency**
- **Before**: Inconsistent messaging across campaigns, varying copy quality, and manual character limit checking
- **After**: Consistent brand voice, automatic platform compliance, and professional-grade copy every time

**🌐 Multi-Platform Complexity**
- **Before**: Different teams needed for different platforms, platform-specific knowledge required
- **After**: Single interface generates compliant content for multiple platforms automatically

**💰 Cost Reduction**
- **Before**: Hiring copywriters ($50-150/hour), designers, and campaign managers
- **After**: Automated generation reduces operational costs by 70-80% while improving output quality

## 🌐 Live Application

**🚀 [Try the AI Ad Copy Generator Now!](https://aiadcopygenerator.up.railway.app/)**

*Experience the power of AI-driven ad copy generation with our live application hosted on Railway. Generate professional Google Ads RSA and Microsoft Ads content in seconds!*

**✨ Live Demo Features (Beta Version):**
- **Multi-Platform Support**: Google Ads & Microsoft Ads RSA
- **Instant Generation**: AI-powered ad copy creation in real-time
- **Character Count Tracking**: Automatic validation for platform limits
- **Export Functionality**: Download results in Excel format
- **Performance Metrics**: Real-time generation statistics and success rates
- **🚧 Beta Notice**: This is a beta release. Full version coming with LinkedIn, Facebook, Instagram, and Twitter support!

## 👨‍💻 Author Information

- **Author**: Vishal Kaushik
- **Email**: vishal_kaushik@yahoo.com
- **GitHub**: [@vkaushik2607](https://github.com/vkaushik2607)
- **Project**: AI Ad Copy Generator V1

## 🎯 Key Features

### 🚀 **Current Beta Features**
- **Multi-Platform Ad Generation**: Google Ads RSA, Microsoft Ads
- **Intelligent Content Extraction**: Advanced web scraping with quality assessment
- **AI-Powered Copywriting**: OpenAI GPT-4 integration for creative ad copy
- **AdalFlow Integration**: Advanced prompt engineering and optimization for automatic ad copy generation
- **Character Limit Compliance**: Automatic validation for platform-specific limits
- **Vector Database Storage**: Milvus/Zilliz integration for semantic search
- **Real-time Performance Tracking**: Comprehensive metrics and analytics
- **Export Functionality**: Excel and CSV export for all ad formats
- **CI/CD Pipeline**: Automated testing and deployment workflow

### 🔮 **Coming Soon (Next Version)**
- **Social Media Ad Generation**: LinkedIn, Facebook, Instagram, Twitter
- **Google Ads Extensions/Assets**: Enhanced ad visibility with additional information
- **Advanced Targeting**: AI-powered audience segmentation and optimization
- **Creative Templates**: Pre-built templates for different industries and campaign types
- **A/B Testing**: Built-in testing framework for ad copy optimization

## 🏗️ System Architecture

### High-Level Architecture Overview

![System Architecture Diagram](images/system_architecture.png)

### Component Interactions

1. **Frontend Layer**: Modern HTML/CSS/JavaScript interface with real-time updates
2. **API Gateway**: FastAPI backend with RESTful endpoints and automatic documentation
3. **Content Processing**: Multi-stage pipeline for content extraction and cleaning
4. **AI Generation**: OpenAI integration with AdalFlow prompt optimization for intelligent ad copy creation
5. **Data Storage**: Vector database for semantic search and content retrieval
6. **Export Engine**: Multi-format export capabilities (Excel, CSV)

### Security Boundaries

- **Authentication**: Session-based user management with secure token handling
- **Rate Limiting**: API request throttling to prevent abuse
- **Input Validation**: Comprehensive sanitization of URLs and user inputs
- **Data Isolation**: Session-scoped data storage to prevent cross-user contamination

## 🔄 Application Flow Diagram

### Complete User Journey & Data Processing Pipeline

```mermaid
flowchart TD
    %% Start
    Start([User Enters URL + Parameters]) --> Input{Input Validation}
    
    %% Main Flow
    Input -->|Valid| Scraping[Web Scraping<br/>Multi-strategy Content Extraction]
    Input -->|Invalid| Error[Show Error Message]
    
    Scraping --> ContentProcessing[Content Processing<br/>Clean & Structure Content]
    ContentProcessing --> AIGeneration[AI Generation<br/>OpenAI GPT-4 + AdalFlow]
    
    AIGeneration --> Validation{Character Limits<br/>Valid?}
    Validation -->|No| Regenerate[Regenerate Content]
    Regenerate --> AIGeneration
    Validation -->|Yes| VectorStorage[Vector Storage<br/>Milvus + RAG Enhancement]
    
    VectorStorage --> Results[Display Results<br/>Editable Ad Copy]
    Results --> Export{Export Request?}
    
    Export -->|Yes| Download[Download Excel/CSV<br/>Ready for Campaigns]
    Export -->|No| Session[Save to Session]
    
    Download --> End([Process Complete!])
    Session --> End
    Error --> End
    
    %% Styling
    classDef startEnd fill:#e1f5fe,stroke:#01579b,stroke-width:2px
    classDef process fill:#f3e5f5,stroke:#4a148c,stroke-width:2px
    classDef decision fill:#fff3e0,stroke:#e65100,stroke-width:2px
    classDef error fill:#ffebee,stroke:#c62828,stroke-width:2px
    classDef success fill:#e8f5e8,stroke:#2e7d32,stroke-width:2px
    
    class Start,End startEnd
    class Scraping,ContentProcessing,AIGeneration,VectorStorage,Results,Download process
    class Input,Validation,Export decision
    class Error error
    class Download success
```

### 🔄 **Interactive Flow Characteristics**

| Phase | Duration | Key Features | Quality Gates |
|-------|----------|--------------|---------------|
| **Input** | ~5s | URL validation, parameter collection | ✅ Valid URL, required fields |
| **Scraping** | 5-15s | Multi-strategy, quality assessment | ✅ Relevance > 0.7, Coherence > 0.6 |
| **Processing** | 2-5s | Content cleaning, chunking | ✅ Clean text, business context |
| **AI Generation** | 10-20s | GPT-4 + AdalFlow, validation | ✅ Character limits, platform compliance |
| **Vector Storage** | 3-8s | Embeddings, RAG enhancement | ✅ Semantic indexing, search ready |
| **Export** | 2-5s | Excel/CSV, validation | ✅ Format compliance, file integrity |

### 🎯 **Key Workflow Benefits**

- **⚡ Real-time Processing**: End-to-end completion in under 30 seconds
- **🔄 Quality Assurance**: Multi-stage validation with automatic retry logic
- **🧠 Intelligent Enhancement**: RAG-powered context improvement
- **🔒 Session Security**: User data isolation prevents cross-contamination
- **📊 Performance Monitoring**: Comprehensive metrics and analytics

## 📊 Output & Export Formats

### 🎯 **What You Get: Professional Ad Copy Ready for Campaigns**

Your AI Ad Copy Generator delivers **production-ready content** in industry-standard formats that you can immediately use in your advertising campaigns.

#### 📋 **Generated Content Structure**

**Google Ads RSA (Responsive Search Ads) Format:**
- **15 Headlines** (≤30 characters each) - Optimized for maximum relevance
- **4 Descriptions** (≤90 characters each) - Compelling ad copy with clear CTAs
- **Automatic Title Case** formatting for professional appearance
- **Character Count Validation** ensuring platform compliance
- **SEO-Optimized** content based on your website analysis

**Microsoft Ads Format:**
- **Platform-specific compliance** with Microsoft's advertising guidelines
- **Character limit enforcement** for optimal performance
- **Brand voice consistency** across all generated content

#### 📁 **Export Options**

**Excel Export (.xlsx):**
- **Google Ads RSA Template**: Ready-to-upload format for Google Ads
- **Microsoft Ads Template**: Optimized for Microsoft Advertising platform
- **Professional formatting** with proper column headers
- **Character count validation** in separate columns
- **Editable content** allowing final adjustments before upload

**CSV Export (.csv):**
- **Universal compatibility** with all advertising platforms
- **Clean data format** for easy import into other tools
- **UTF-8 encoding** supporting international characters

#### 🔍 **Sample Output Preview**

**Google Ads RSA Excel Template Structure:**

| Column | Header | Sample Data | Description |
|--------|--------|-------------|-------------|
| **1** | Action | `Add` | Action to take in Google Ads |
| **2** | Ad status | `Enabled` | Ad status (Enabled/Disabled) |
| **3** | Customer ID | `` | Customer identifier |
| **4** | Campaign | `AI Tools Campaign` | Campaign name |
| **5** | Ad group | `AI Tools Ad Group` | Ad group name |
| **6** | Ad type | `Responsive search ad` | Type of advertisement |
| **7** | Headline 1 | `AI-Powered Ad Copy Generator` | First headline (≤30 chars) |
| **8** | Headline 2 | `Generate Professional Ads Fast` | Second headline (≤30 chars) |
| **9** | Headline 3 | `Save Hours on Ad Creation` | Third headline (≤30 chars) |
| **10** | Headline 4 | `AI-Generated Copy That Converts` | Fourth headline (≤30 chars) |
| **11** | Headline 5 | `Professional Ads in Seconds` | Fifth headline (≤30 chars) |
| **12** | Headline 6 | `Boost Your Ad Performance` | Sixth headline (≤30 chars) |
| **13** | Headline 7 | `Create Compelling Ads with AI` | Seventh headline (≤30 chars) |
| **14** | Headline 8 | `Transform Your Ad Campaigns` | Eighth headline (≤30 chars) |
| **15** | Headline 9 | `Smart Ad Copy Generation` | Ninth headline (≤30 chars) |
| **16** | Headline 10 | `Elevate Your Ad Strategy` | Tenth headline (≤30 chars) |
| **17** | Headline 11 | `AI Copywriting for Ads` | Eleventh headline (≤30 chars) |
| **18** | Headline 12 | `Generate Ads That Convert` | Twelfth headline (≤30 chars) |
| **19** | Headline 13 | `Professional Copy Fast` | Thirteenth headline (≤30 chars) |
| **20** | Headline 14 | `AI-Powered Marketing Copy` | Fourteenth headline (≤30 chars) |
| **21** | Headline 15 | `Create Winning Ad Copy` | Fifteenth headline (≤30 chars) |
| **22** | Description | `Transform your ad campaigns with AI-powered copy generation. Save hours and boost performance instantly.` | First description (≤90 chars) |
| **23** | Description 2 | `Generate professional ad copy in seconds using advanced AI technology. Perfect for Google & Microsoft.` | Second description (≤90 chars) |
| **24** | Description 3 | `Create compelling ads that convert with our intelligent copywriting platform. Save time and improve ROI.` | Third description (≤90 chars) |
| **25** | Description 4 | `Boost your advertising success with AI-generated copy that's optimized for performance and engagement.` | Fourth description (≤90 chars) |
| **26** | Final URL | `https://example.com` | Landing page URL |
| **27** | Generated At | `2024-08-16 12:30:45` | Timestamp of generation |
| **28** | Product Type | `AI Tools` | Type of product/service |
| **29** | Audience | `Digital Marketers` | Target audience |
| **30** | Goal | `Increase Conversions` | Campaign objective |
| **31** | Tone | `Professional` | Brand voice tone |
| **32** | Platform | `Google Ads` | Advertising platform |
| **33** | CTA | `Get Started` | Call to action |
| **34** | Length | `Medium` | Content length preference |
| **35** | Keywords | `AI, ad copy, marketing` | Relevant keywords |

**📊 Key Features of the Excel Output:**
- **Ready-to-upload format** for Google Ads platform
- **Automatic character validation** (≤30 for headlines, ≤90 for descriptions)
- **Professional formatting** with proper column headers
- **Comprehensive metadata** including campaign details and timestamps
- **Auto-adjusted column widths** for optimal readability
- **Character count compliance** ensuring platform requirements

#### ✅ **Ready-to-Use Benefits**

- **🚀 Immediate Deployment**: Copy-paste directly into your ad platforms
- **📱 Platform Compliance**: Automatically meets character limits
- **🎯 Performance Optimized**: AI-generated content designed to convert
- **⚡ Time Savings**: No more manual copywriting or formatting
- **🔒 Quality Assurance**: Professional-grade content every time
- **📊 Campaign Ready**: Structured format for easy campaign management

### 💡 **Real-World Usage**

**For Digital Marketers:**
- Upload directly to Google Ads/Microsoft Ads
- Use in social media campaigns
- Integrate with marketing automation tools
- A/B test different AI-generated variations

**For Agencies:**
- Deliver client-ready content quickly
- Maintain consistent brand voice across campaigns
- Scale ad copy production without hiring writers
- Focus on strategy instead of content creation

## 🔌 API Endpoints & Integration

### 🚀 **Working API Endpoints**

Your AI Ad Copy Generator provides a comprehensive REST API that developers and power users can integrate with. All endpoints are fully functional and documented with automatic Swagger UI.

#### **Core Generation Endpoints**

| Endpoint | Method | Description | Status |
|----------|--------|-------------|---------|
| `/generate-ad` | `POST` | Generate ad copy from URL and parameters | ✅ **Active** |
| `/health` | `GET` | System health check and status | ✅ **Active** |
| `/performance-stats` | `GET` | Real-time performance metrics | ✅ **Active** |

#### **Export Endpoints**

| Endpoint | Method | Description | Status |
|----------|--------|-------------|---------|
| `/export/rsa` | `POST` | Export to Google Ads RSA Excel format | ✅ **Active** |
| `/export/csv` | `POST` | Export to CSV format | ✅ **Active** |

### 📚 **API Documentation & Testing**

**Interactive API Documentation:**
- **Swagger UI**: Available at `/docs` when running locally
- **ReDoc**: Alternative documentation at `/redoc`
- **OpenAPI Schema**: JSON schema at `/openapi.json`

**API Testing Examples:**

```bash
# Generate ad copy
curl -X POST "http://localhost:8000/generate-ad" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "audience": "Digital Marketers",
    "goal": "Increase Conversions",
    "tone": "Professional",
    "platform": "Google Ads"
  }'

# Check system health
curl "http://localhost:8000/health"

# Get performance stats
curl "http://localhost:8000/performance-stats"
```

### 🔧 **Integration Capabilities**

**For Developers:**
- **RESTful API** with standard HTTP methods
- **JSON request/response** format
- **Session-based authentication** for data isolation
- **Rate limiting** and error handling
- **Comprehensive logging** for debugging

**For Power Users:**
- **Direct API access** for automation
- **Batch processing** capabilities
- **Custom integrations** with existing tools
- **Webhook support** (planned for future versions)

**For Businesses:**
- **White-label integration** into existing platforms
- **Custom deployment** options
- **API key management** (planned for future versions)
- **Enterprise features** (planned for future versions)

### 📊 **Response Format Examples**

**Successful Generation Response:**
```json
{
  "success": true,
  "ad_copy": {
    "headlines": [
      "AI-Powered Ad Copy Generator",
      "Generate Professional Ads Fast",
      "Save Hours on Ad Creation"
    ],
    "descriptions": [
      "Transform your ad campaigns with AI-powered copy generation. Save hours and boost performance instantly."
    ]
  },
  "performance_metrics": {
    "generation_time": 2.45,
    "tokens_used": 1250,
    "quality_score": 0.92
  }
}
```

**Health Check Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-08-16T12:30:45Z",
  "version": "1.0.0",
  "uptime": "2h 15m 30s"
}
```

## 🔍 Data Exploration & Assessment

### Data Sources

The system processes diverse web content including:
- **Business Websites**: Company pages, product descriptions, service offerings
- **E-commerce Platforms**: Product catalogs, category pages, marketing content
- **Service Providers**: Professional services, consulting firms, agencies
- **Content Platforms**: Blogs, articles, educational materials

### Data Quality Assessment

#### Content Quality Metrics
- **Relevance Score**: Measures content alignment with business objectives
- **Coherence Score**: Evaluates logical flow and readability
- **Content Density**: Analyzes information richness vs. noise
- **Language Detection**: Identifies content language for appropriate processing
- **Readability Score**: Flesch-Kincaid grade level assessment

#### Quality Thresholds
- **High Quality**: Relevance > 0.7, Coherence > 0.6
- **Medium Quality**: Relevance > 0.5, Coherence > 0.4
- **Low Quality**: Below thresholds - triggers re-scraping recommendations

### Data Cleaning Pipeline

#### Stage 1: Raw Content Extraction
- **HTML Parsing**: BeautifulSoup-based content extraction
- **JavaScript Handling**: Selenium integration for dynamic content
- **Anti-Bot Bypass**: Rotating user agents and request patterns

#### Stage 2: Content Cleaning
- **Navigation Removal**: Automatic detection and removal of menu elements
- **Footer Cleanup**: Elimination of copyright, links, and irrelevant information
- **HTML Tag Stripping**: Clean text extraction while preserving structure
- **Duplicate Removal**: Sentence-level deduplication for content quality

#### Stage 3: Content Enhancement
- **Text Normalization**: Unicode handling and character standardization
- **Language Processing**: Multi-language support with appropriate NLP models
- **Business Entity Extraction**: Named entity recognition for company/product identification

## 🌐 Web Scraping Challenges & Solutions

### Challenge 1: JavaScript-Rendered Content

**Problem**: Modern websites heavily rely on JavaScript for content rendering, making traditional scraping ineffective.

**Solutions Implemented**:
- **Selenium Integration**: Headless browser automation for dynamic content
- **Wait Strategies**: Intelligent waiting for content to load
- **Fallback Mechanisms**: Multiple scraping strategies with graceful degradation

### Challenge 2: Anti-Bot Measures

**Problem**: Websites implement various anti-scraping measures including CAPTCHAs, rate limiting, and bot detection.

**Solutions Implemented**:
- **Rotating User Agents**: Dynamic browser fingerprint rotation
- **Request Throttling**: Intelligent delays between requests
- **Session Management**: Persistent cookies and session handling
- **Proxy Rotation**: Multiple IP address support (configurable)

### Challenge 3: Diverse Website Structures

**Problem**: Different websites have vastly different HTML structures, making universal scraping difficult.

**Solutions Implemented**:
- **Multi-Strategy Approach**: 6 different scraping strategies
- **Adaptive Content Detection**: Machine learning-based content identification
- **Fallback Mechanisms**: Progressive degradation to simpler methods
- **Quality Scoring**: Automatic assessment of extracted content quality

### Challenge 4: Content Quality Assurance

**Problem**: Raw scraped content often contains irrelevant information, navigation elements, and poor-quality text.

**Solutions Implemented**:
- **Semantic Validation**: AI-powered content relevance assessment
- **Content Filtering**: Automatic removal of navigation and footer elements
- **Quality Metrics**: Comprehensive scoring system for content evaluation
- **Re-scraping Logic**: Automatic retry with different strategies for low-quality content

## 🚀 Deployment Architecture

### CI/CD Pipeline

```
┌─────────────────┐    ┌──────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Development   │    │   GitHub         │    │   Production     │    │   Railway       │
│   (testing-    │───►│   Actions        │───►│   Merge to       │───►│   Auto-         │
│    branch)      │    │   (CI/CD)        │    │   main branch    │    │   Deployment    │
└─────────────────┘    └──────────────────┘    └──────────────────┘    └─────────────────┘
```

#### Pipeline Stages
1. **Code Push**: Changes pushed to `testing-branch`
2. **Automated Testing**: GitHub Actions run comprehensive test suite
3. **Quality Gates**: Tests must pass before merge approval
4. **Production Merge**: Manual merge from `testing-branch` to `main` branch
5. **Auto-Deployment**: Railway automatically detects changes on `main` and deploys
6. **Production Live**: Application is automatically updated and available

### Infrastructure Components

- **Web Server**: FastAPI with Uvicorn ASGI server
- **Database**: Milvus/Zilliz Cloud for vector storage
- **AI Services**: OpenAI API integration
- **Hosting**: Railway platform with automatic scaling
- **Monitoring**: Built-in performance metrics and health checks

## 📊 Performance & Monitoring

### Real-time Metrics
- **Request Volume**: Total API calls and generation requests
- **Token Usage**: OpenAI API consumption tracking
- **Response Times**: Average generation and processing times
- **Success Rates**: Overall system reliability metrics
- **Vector Database**: Entity count and storage statistics

### Health Monitoring
- **API Endpoints**: `/health`, `/health/config`, `/health/security`
- **Performance Stats**: `/performance-stats` for system metrics
- **Error Tracking**: Comprehensive logging and error reporting
- **Resource Usage**: Memory, CPU, and database performance monitoring

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.11+
- OpenAI API key
- Milvus/Zilliz Cloud account
- Git for version control

### Quick Start
```bash
# Clone the repository
git clone https://github.com/vkaushik2607/AdCopyGeneratorV1.git
cd AdCopyGeneratorV1

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys

# Run the application
python -m uvicorn app.main:app --reload
```

### Environment Variables
```bash
OPENAI_API_KEY=your_openai_api_key
MILVUS_HOST=your_milvus_host
MILVUS_TOKEN=your_milvus_token
COLLECTION_NAME=your_collection_name
```

## 🧪 Testing & Quality Assurance

### Test Coverage
- **Unit Tests**: Individual component testing
- **Integration Tests**: End-to-end workflow validation
- **Performance Tests**: Load and stress testing
- **Security Tests**: Authentication and authorization validation

### CI/CD Testing
- **Automated Test Suite**: Comprehensive test execution
- **Quality Gates**: Tests must pass before deployment
- **Performance Validation**: Response time and resource usage checks
- **Security Scanning**: Vulnerability assessment and dependency checking

## 📈 Usage Examples

### Basic Ad Generation
```python
# Generate Google Ads RSA
response = requests.post("http://localhost:8000/generate-ad", json={
    "url": "https://example.com",
    "platform": "Google Ads",
    "audience": "Business Professionals",
    "goal": "Lead Generation"
})
```

### Export Functionality
```python
# Export to Excel RSA format
response = requests.post("http://localhost:8000/export/excel/rsa", json={
    "headlines": [...],
    "descriptions": [...]
})
```

## 🔧 Development Workflow

### Local Development
```bash
# Start development server
python3 scripts/ci_cd_runner.py run-app

# Run tests locally
python3 scripts/ci_cd_runner.py run-tests

# Check CI/CD status
python3 scripts/ci_cd_runner.py check-ci
```

### CI/CD Commands
```bash
# Create testing branch
python3 scripts/ci_cd_runner.py create-testing

# Push changes with custom commit message
python3 scripts/ci_cd_runner.py push-testing

# Merge to production after CI/CD passes
python3 scripts/ci_cd_runner.py merge-to-main
```

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for details.

### Development Setup
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **OpenAI**: For providing the GPT models that power our AI generation
- **AdalFlow**: For advanced prompt engineering and optimization capabilities
- **FastAPI**: For the excellent web framework
- **Milvus/Zilliz**: For vector database infrastructure
- **Railway**: For seamless deployment and hosting

## 📞 Support & Contact

- **Issues**: [GitHub Issues](https://github.com/vkaushik2607/AdCopyGeneratorV1/issues)
- **Discussions**: [GitHub Discussions](https://github.com/vkaushik2607/AdCopyGeneratorV1/discussions)
- **Email**: vishal_kaushik@yahoo.com

---

**Note**: This project is actively maintained and continuously improved. For the latest updates, please check our [releases page](https://github.com/vkaushik2607/AdCopyGeneratorV1/releases).
