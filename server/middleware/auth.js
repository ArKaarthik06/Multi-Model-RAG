const passport = require('passport');

/**
 * JWT authentication middleware.
 * Protects routes by requiring a valid JWT Bearer token.
 * Attaches the authenticated user to req.user on success.
 * @param {import('express').Request} req
 * @param {import('express').Response} res
 * @param {import('express').NextFunction} next
 */
const authenticate = (req, res, next) => {
  passport.authenticate('jwt', { session: false }, (err, user, info) => {
    if (err) {
      return next(err);
    }

    if (!user) {
      return res.status(401).json({
        success: false,
        message: info?.message || 'Unauthorized. Please provide a valid token.',
      });
    }

    req.user = user;
    next();
  })(req, res, next);
};

/**
 * Role-based authorization middleware.
 * Must be used after the authenticate middleware.
 * @param {...string} roles - Allowed roles
 * @returns {import('express').RequestHandler}
 */
const authorize = (...roles) => {
  return (req, res, next) => {
    if (!req.user) {
      return res.status(401).json({
        success: false,
        message: 'Unauthorized. Please log in first.',
      });
    }

    if (!roles.includes(req.user.role)) {
      return res.status(403).json({
        success: false,
        message: 'Forbidden. You do not have permission to access this resource.',
      });
    }

    next();
  };
};

module.exports = { authenticate, authorize };
