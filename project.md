Automatic Face Blurring to Protect Privacy in Images/Video (Group: AI/ML) Đang thực hiện
Cloud Computing đợt 2- HK1 2026-2027 · Môn học

Giảng viên hướng dẫn (GVHD): Huỳnh Xuân Phụng

Build a pipeline to detect faces and license plates and blur them before publishing images.

Sản phẩm dự kiến:
S3 upload -> Lambda calling Rekognition DetectFaces/DetectText -> blurring with Pillow/OpenCV; frame extraction for video with FFmpeg (Batch); before/after comparison.

Yêu cầu SV:
Specific requirements: Services: Rekognition, Lambda, S3, AWS Batch (optional), Step Functions. Use only images with consent or public data.

Path to a large-scale special topic: • The 4-week course result is Phase 1 (a working version with report and evidence). The section below gives the special-topic name, Phase 2, Phase 3 and the research direction. • Phases 2-3 are for the major design project, graduation special topic or student research; duration and group size are decided by the supervising lecturer. • Any further development must keep the AWS Learner Lab constraints (regions, LabRole, instance limits, budget) and reuse the Phase 1 IaC/source code. • The research part needs a research question, an experimental method, measurements on AWS and a comparison with alternative approaches.

Path to a large-scale special topic (this topic): Large-scale special topic: regulation-compliant image data anonymization platform.

Phase 2: parallel processing of long videos.
Phase 3: human review (human-in-the-loop).
Research: re-identification risk assessment.
4-week plan (each student at least 8 hours/week): • Week 1: study the services, design the architecture, draw the diagram, set up the foundation (VPC/IAM LabRole/S3...), and apply tags. • Week 2: implement the core features on AWS and test each component. • Week 3: integration, security, monitoring (CloudWatch), and automation/IaC where applicable. • Week 4: overall testing, cost optimization, resource cleanup, and writing the report and demo.

General requirements: • Groups of up to 2 students; complete within 4 weeks; submit a weekly worklog recording each student's role and number of hours. • LLM/AI (ChatGPT, Claude, Amazon Q Developer, ...) may be used for reference, code generation and debugging, but all resources must be actually deployed and run on AWS Learner Lab. State clearly which parts were AI-assisted; students must be able to explain every configuration/piece of code at the oral examination. • Use only regions us-east-1/us-west-2; use LabRole/LabInstanceProfile (do not create IAM users/roles); EC2 nano to large only, at most 9 instances and at most 32 vCPU running simultaneously per region; EBS at most 100 GB (gp2/gp3). • Tag resources with Project/Owner; stop/delete resources after each session; report the final cost at the end of the round. • Evidence: console/CLI screenshots (showing Account ID, Region and time), source code/templates on Git, report + architecture diagram, and a demo video of at most 10 minutes.

github: https://github.com/thienbao184841-debug/Automatic-Face-Blurring.git